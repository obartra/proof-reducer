import Lean

open Lean Elab

namespace Stage1
unsafe def dependencies (e : Expr) : Array Name := Id.run do
  let mut visited : Std.HashSet USize := {}
  let mut names : Std.HashSet Name := {}
  let mut stack := #[e]
  while !stack.isEmpty do
    let e := stack.back!
    stack := stack.pop
    let address := ptrAddrUnsafe e
    if visited.contains address then continue
    visited := visited.insert address
    match e with
    | .const n _ => names := names.insert n
    | .app f a => stack := (stack.push f).push a
    | .lam _ t b _ | .forallE _ t b _ => stack := (stack.push t).push b
    | .letE _ t v b _ => stack := ((stack.push t).push v).push b
    | .mdata _ b => stack := stack.push b
    | .proj n _ b => names := names.insert n; stack := stack.push b
    | _ => pure ()
  return names.toArray

def putJson (path : String) (x : Json) : IO Unit :=
  IO.FS.writeFile path (x.compress ++ "\n")

def ownModule (env : Environment) (name : Name) : IO Name := do
  let some idx := env.getModuleIdxFor? name
    | throw (IO.userError s!"no owner for {name}")
  return env.header.moduleNames[idx.toNat]!

unsafe def imported (modules : Array Name) : IO Environment :=
  importModules (modules.map fun n => {module := n}) {} (loadExts := true)

/-- Follow only the statement type, then the types and bodies of its data dependencies. -/
unsafe def statement (input output : String) : IO Unit := do
  let req ← IO.ofExcept (Json.parse (← IO.FS.readFile input))
  let owner ← IO.ofExcept (req.getObjValAs? String "module")
  let roots ← IO.ofExcept (req.getObjValAs? (Array String) "roots")
  let target ← IO.ofExcept (req.getObjValAs? String "target")
  let env ← imported #[owner.toName]
  let some ci := env.find? target.toName | throw (IO.userError "missing target")
  unless ci.isTheorem && (← ownModule env ci.name).toString == owner do
    throw (IO.userError "expected a theorem in the requested module")
  let render := fun (e : Expr) => (Meta.ppExpr e).run' |>.toIO
    {fileName := "<statement>", fileMap := default,
     options := ({} : Options).setBool `pp.fullNames true |>.setBool `pp.universes true
       |>.setBool `pp.explicit true |>.setBool `pp.notation false |>.setBool `pp.proofs true
       |>.setBool `pp.deepTerms true |>.set `pp.maxSteps (1000000000 : Nat)}
    {env := env}
  let mut pending := (dependencies ci.type).map fun n => (n, false)
  let mut seen : Std.HashSet Name := {}
  let mut visiting : Std.HashSet Name := {}
  let mut imports : Std.HashSet String := {}
  let mut defs : Array Json := #[]
  while !pending.isEmpty do
    let (n, ready) := pending.back!
    pending := pending.pop
    if seen.contains n then continue
    let origin := (← ownModule env n).toString
    if !roots.contains origin then
      if !(origin == "Init" || origin.startsWith "Init.") then imports := imports.insert origin
      seen := seen.insert n
      continue
    let some (.defnInfo info) := env.find? n
      | throw (IO.userError s!"unsupported root dependency {n}")
    unless ready do
      if visiting.contains n then throw (IO.userError s!"recursive definition {n}")
      visiting := visiting.insert n
      pending := pending.push (n, true)
      for dep in dependencies info.type ++ dependencies info.value do
        pending := pending.push (dep, false)
      continue
    seen := seen.insert n
    defs := defs.push (Json.mkObj [("name", toJson n.toString),
      ("levels", toJson (info.levelParams.map Name.toString)),
      ("type", toJson (← render info.type).1.pretty), ("body", toJson (← render info.value).1.pretty)])
  putJson output (Json.mkObj [("target", toJson target), ("type", toJson (← render ci.type).1.pretty),
    ("levels", toJson (ci.levelParams.map Name.toString)), ("definitions", .arr defs),
    ("imports", toJson imports.toArray)])

end Stage1

unsafe def main (args : List String) : IO Unit := do
  Lean.initSearchPath (← Lean.findSysroot)
  Lean.enableInitializersExecution
  match args with
  | ["statement", input, output] => Stage1.statement input output
  | _ => throw (IO.userError "expected statement request and output")
