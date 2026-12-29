import Lean

open Lean

namespace ProofReducer.RootAnalysis

partial def encodeName : Name → Json
  | .anonymous => .arr #[]
  | .str p s => match encodeName p with
    | .arr xs => .arr (xs.push (toJson s))
    | _ => unreachable!
  | .num p n => match encodeName p with
    | .arr xs => .arr (xs.push (toJson n))
    | _ => unreachable!

def decodeName (value : Json) : Except String Name := do
  let parts ← value.getArr?
  let mut result := Name.anonymous
  for part in parts do
    match part.getStr? with
    | .ok text => result := .str result text
    | .error _ => result := .num result (← part.getNat?)
  return result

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

def family (ci : ConstantInfo) : Array Name :=
  match ci with
  | .inductInfo i => i.all.toArray ++ i.ctors.toArray
  | .ctorInfo i => #[i.induct]
  | .recInfo i => i.all.toArray
  | _ => #[]

/-- Planning metadata only. Never imports an Environment or executes extensions.
Dependency bodies are neither walked nor serialized. Processes retain at most
one bounded batch of compacted parts; process exit releases those regions. -/
unsafe def scan (input output : String) : IO Unit := do
  let request ← IO.ofExcept <| Json.parse (← IO.FS.readFile input)
  let modules ← IO.ofExcept <| request.getObjValAs? (Array String) "modules"
  let root ← IO.ofExcept <| request.getObjValAs? Bool "root"
  let keys ← IO.ofExcept <| request.getObjValAs? (Array Json) "wanted"
  let mut wanted : Std.HashSet Name := {}
  for key in keys do wanted := wanted.insert (← IO.ofExcept (decodeName key))
  let handle ← if output == "-" then IO.getStdout else
    IO.FS.Stream.ofHandle <$> IO.FS.Handle.mk output .write
  let mut bytes := 0
  let mut completed := 0
  for module in modules do
    if completed >= 256 then break
    let path ← findOLean module.toName
    let mut paths := #[path]
    for level in #[OLeanLevel.server, OLeanLevel.private] do
      let extra := level.adjustFileName path
      if ← extra.pathExists then paths := paths.push extra
    let mut size := 0
    for part in paths do size := size + (← part.metadata).byteSize
    if completed > 0 && bytes + size > 384 * 1024 * 1024 then break
    bytes := bytes + size
    let parts ← readModuleDataParts paths
    let some (md, _) := parts.back?
      | throw (IO.userError s!"missing module data for {module}")
    unless md.constNames.size == md.constants.size do
      throw (IO.userError s!"invalid declaration count for {module}")
    let mut records := #[]
    for name in md.constNames, info in md.constants do
      unless root || wanted.contains name do continue
      let edges := if root then
        dependencies info.type ++
          ((info.value? (allowOpaque := true)).map dependencies).getD #[] ++ family info
        else #[]
      let kind := if info.isTheorem then "theorem" else match info with
        | .axiomInfo _ => "axiom"
        | _ => "other"
      records := records.push <| Json.mkObj [
        ("key", encodeName name), ("name", toJson name.toString),
        ("theorem", toJson info.isTheorem), ("kind", toJson kind),
        ("typeHash", toJson (hash info.type).toNat),
        ("edges", .arr (edges.map encodeName))]
    handle.putStrLn (Json.mkObj [
      ("module", toJson module), ("root", toJson root),
      ("imports", toJson (md.imports.map (·.module.toString))),
      ("total", toJson md.constNames.size), ("records", .arr records)]).compress
    handle.flush
    completed := completed + 1
  handle.putStrLn (Json.mkObj [("complete", toJson true),
    ("modules", toJson completed), ("input_bytes", toJson bytes)]).compress

end ProofReducer.RootAnalysis

namespace ProofReducer.RootAnalysis

/-- One compiled-data process, with no Environment or extension initialization.
Only root declarations and requested dependency name metadata are serialized.
The transient constant table supplies exact reachability for shared theorem
realizations; it is not an imported environment or kernel acceptance. -/
unsafe def collect (input output : String) : IO Unit := do
  let request ← IO.ofExcept <| Json.parse (← IO.FS.readFile input)
  let roots ← IO.ofExcept <| request.getObjValAs? (Array String) "modules"
  let targets ← IO.ofExcept <| request.getObjValAs? (Array String) "targets"
  -- Modules that can repeat names of the roots, such as a Comparator challenge.
  -- They share the dependency files that are read here, and nothing else.
  let separate := (request.getObjValAs? (Array String) "separate").toOption.getD #[]
  let rootSet : Std.HashSet Name := roots.foldl (fun s n => s.insert n.toName) {}
  let separateSet : Std.HashSet Name := separate.foldl (fun s n => s.insert n.toName) {}
  let mut mainModules : Option Nat := none
  let mut loaded : Std.HashMap Name ModuleData := {}
  let mut regions : Array CompactedRegion := #[]
  let mut order : Array Name := #[]
  let mut done : Std.HashSet Name := {}
  let mut visiting : Std.HashSet Name := {}
  let mut pending := (separate.reverse ++ roots.reverse).map fun n => (n.toName, false)
  let mut bytes := 0
  while !pending.isEmpty do
    if mainModules.isNone && pending.size == separate.size then mainModules := some order.size
    let (module, finished) := pending.back!
    pending := pending.pop
    if done.contains module then continue
    if finished then
      visiting := visiting.erase module
      done := done.insert module
      order := order.push module
      continue
    if visiting.contains module then throw (IO.userError s!"compiled import cycle at {module}")
    let path ← findOLean module
    let mut paths := #[path]
    for level in #[OLeanLevel.server, OLeanLevel.private] do
      let extra := level.adjustFileName path
      if ← extra.pathExists then paths := paths.push extra
    for part in paths do bytes := bytes + (← part.metadata).byteSize
    -- Logical input admission is separate from the unchanged RSS/footprint
    -- guards. Current corpora contain about 7.3 GB of these compiled parts.
    if bytes > 12 * 1024 * 1024 * 1024 then
      throw (IO.userError "compiled metadata input exceeds the bounded one-process profile")
    let parts ← readModuleDataParts paths
    let some (md, _) := parts.back? | throw (IO.userError s!"missing module data for {module}")
    unless md.constNames.size == md.constants.size do
      throw (IO.userError s!"invalid declaration count for {module}")
    for part in parts do regions := regions.push part.2
    loaded := loaded.insert module md
    visiting := visiting.insert module
    pending := pending.push (module, true)
    for imp in md.imports.reverse do pending := pending.push (imp.module, false)
  let mainSize := mainModules.getD order.size
  if (order.extract 0 mainSize).any separateSet.contains then
    throw (IO.userError "a separate module is imported by a root module")
  let mut table : Std.HashMap Name (Name × ConstantInfo) := {}
  for module in order.extract 0 mainSize do
    let md := loaded[module]!
    if !rootSet.contains module && md.imports.any (fun i => rootSet.contains i.module) then
      throw (IO.userError "dependency module imports root package; boundary unsupported")
    for name in md.constNames, info in md.constants do
      if let some (owner, previous) := table[name]? then
        let safeKind := (previous.isTheorem || previous.isAxiom) && (info.isTheorem || info.isAxiom)
        unless safeKind && previous.type == info.type do
          throw (IO.userError s!"ambiguous compiled declaration {name}")
        if info.isTheorem || !previous.isTheorem then table := table.insert name (owner, info)
      else table := table.insert name (module, info)
  let mut wanted : Std.HashSet Name := {}
  let mut rootNames : Std.HashSet Name := {}
  for module in roots do
    for name in loaded[module.toName]!.constNames do
      wanted := wanted.insert name
      rootNames := rootNames.insert name
    for info in loaded[module.toName]!.constants do
      for name in dependencies info.type ++ ((info.value? (allowOpaque := true)).map dependencies).getD #[] ++ family info do
        wanted := wanted.insert name
  for module in separate do
    let md := loaded[module.toName]!
    for name in md.constNames, info in md.constants do
      wanted := wanted.insert name
      for name in dependencies info.type ++ ((info.value? (allowOpaque := true)).map dependencies).getD #[] ++ family info do
        wanted := wanted.insert name
  let mut seen : Std.HashSet Name := {}
  let mut frontier := targets.map String.toName
  while !frontier.isEmpty do
    let name := frontier.back!
    frontier := frontier.pop
    if seen.contains name then continue
    let some (_, info) := table[name]? | throw (IO.userError s!"missing compiled cone constant {name}")
    seen := seen.insert name
    frontier := frontier ++ dependencies info.type ++
      ((info.value? (allowOpaque := true)).map dependencies).getD #[] ++ family info
  let handle ← if output == "-" then IO.getStdout else
    IO.FS.Stream.ofHandle <$> IO.FS.Handle.mk output .write
  for module in order, position in [0:order.size] do
    let md := loaded[module]!
    let isRoot := rootSet.contains module || separateSet.contains module
    let mut records := #[]
    for name in md.constNames, info in md.constants do
      unless isRoot || wanted.contains name do continue
      let edges := if isRoot then dependencies info.type ++
        ((info.value? (allowOpaque := true)).map dependencies).getD #[] ++ family info else #[]
      let kind := if info.isTheorem then "theorem" else if info.isAxiom then "axiom" else "other"
      records := records.push <| Json.mkObj [
        ("key", encodeName name), ("name", toJson name.toString),
        ("theorem", toJson info.isTheorem), ("kind", toJson kind),
        ("typeHash", toJson (hash info.type).toNat), ("edges", .arr (edges.map encodeName))]
    handle.putStrLn (Json.mkObj [("module", toJson module.toString),
      ("root", toJson isRoot), ("separate", toJson (decide (mainSize ≤ position))), ("imports", toJson (md.imports.map (·.module.toString))),
      ("total", toJson md.constNames.size), ("records", .arr records)]).compress
  let cone := seen.toArray.filter rootNames.contains
  let axioms := (seen.toArray.filter fun name => table[name]!.2.isAxiom).map Name.toString
  let owners := cone.map fun name => Json.mkObj [("key", encodeName name),
    ("module", toJson table[name]!.1.toString)]
  handle.putStrLn (Json.mkObj [("root_cone", .arr (cone.map encodeName)),
    ("owners", .arr owners), ("axioms", toJson axioms), ("targets", toJson targets), ("roots", toJson roots)]).compress
  handle.putStrLn (Json.mkObj [("complete", toJson true), ("modules", toJson order.size),
    ("input_bytes", toJson bytes), ("regions", toJson regions.size)]).compress

end ProofReducer.RootAnalysis

unsafe def main (args : List String) : IO Unit := do
  let [input, output] := args | throw (IO.userError "expected request output")
  Lean.initSearchPath (← Lean.findSysroot)
  let request ← IO.ofExcept <| Json.parse (← IO.FS.readFile input)
  if (request.getObjValAs? Bool "closure").toOption.getD false then
    ProofReducer.RootAnalysis.collect input output
  else ProofReducer.RootAnalysis.scan input output
