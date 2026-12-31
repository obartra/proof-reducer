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

def family (ci : ConstantInfo) : Array Name :=
  match ci with
  | .inductInfo i => i.all.toArray ++ i.ctors.toArray
  | .ctorInfo i => #[i.induct]
  | .recInfo i => i.all.toArray
  | _ => #[]

unsafe def direct (ci : ConstantInfo) : Array Name :=
  dependencies ci.type ++ ((ci.value? (allowOpaque := true)).map dependencies).getD #[]

partial def encodeName : Name → Json
  | .anonymous => Json.arr #[]
  | .str p s => match encodeName p with
    | .arr xs => Json.arr (xs.push (toJson s))
    | _ => unreachable!
  | .num p n => match encodeName p with
    | .arr xs => Json.arr (xs.push (toJson n))
    | _ => unreachable!


def putJson (path : String) (x : Json) : IO Unit :=
  IO.FS.writeFile path (x.compress ++ "\n")

def ownModule (env : Environment) (name : Name) : IO Name := do
  let some idx := env.getModuleIdxFor? name
    | throw (IO.userError s!"no owner for {name}")
  return env.header.moduleNames[idx.toNat]!

unsafe def imported (modules : Array Name) : IO Environment :=
  importModules (modules.map fun n => {module := n}) {} (loadExts := true)

unsafe def closure (input output : String) : IO Unit := do
  let env ← imported #[(← IO.FS.readFile input).trimAscii.toString.toName]
  putJson output (toJson (env.header.moduleNames.map Name.toString))

unsafe def index (input output : String) : IO Unit := do
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile input))
  let modules ← IO.ofExcept (data.getObjValAs? (Array String) "modules")
  let env ← imported (modules.map String.toName)
  let mut rows := #[]
  for m in modules do
    let modName := m.toName
    let some idx := env.header.moduleNames.idxOf? modName
      | throw (IO.userError s!"missing imported module {m}")
    let md := env.header.moduleData[idx]!
    let mut names := #[]
    unless md.constNames.size == md.constants.size do
      throw (IO.userError s!"invalid declaration count for {m}")
    for n in md.constNames, stored in md.constants do
      let owner ← ownModule env n
      let some ci := env.find? n | throw (IO.userError s!"missing declaration {n}")
      if owner != modName && !(ci.isTheorem && stored.isTheorem && ci.type == stored.type) then
        throw (IO.userError s!"inconsistent module owner for {n}")
      names := names.push <| Json.mkObj [
        ("key", encodeName n), ("name", toJson n.toString), ("theorem", toJson ci.isTheorem),
        ("canonical_module", toJson owner.toString)]
    rows := rows.push <| Json.mkObj [
      ("module", toJson m), ("imports", toJson (md.imports.map (·.module.toString))),
      ("declarations", .arr names)]
  putJson output (.arr rows)

/-- Same compiled module parts as the stock checker. The caller bounds this
batch and never uses raw module data as kernel evidence. -/
unsafe def stream (input output : String) : IO Unit := do
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile input))
  let modules ← IO.ofExcept (data.getObjValAs? (Array String) "modules")
  let indexed ← IO.ofExcept (data.getObjValAs? (Array String) "indexed")
  let mut seen : Std.HashSet String := indexed.foldl (fun acc name => acc.insert name) {}
  let mut pending := modules.reverse
  let mut completed := 0
  let mut bytes := 0
  let handle : IO.FS.Stream ← if output == "-" then (IO.getStdout : IO IO.FS.Stream) else
    IO.FS.Stream.ofHandle <$> IO.FS.Handle.mk output .write
  while !pending.isEmpty && completed < 128 do
    let module := pending.back!
    pending := pending.pop
    if seen.contains module then continue
    let path ← findOLean module.toName
    let mut paths := #[path]
    for level in #[OLeanLevel.server, OLeanLevel.private] do
      let extra := level.adjustFileName path
      if ← extra.pathExists then paths := paths.push extra
    let mut size := 0
    for part in paths do
      size := size + (← part.metadata).byteSize
    if completed > 0 && bytes + size > 192 * 1024 * 1024 then break
    bytes := bytes + size
    seen := seen.insert module
    completed := completed + 1
    let parts ← readModuleDataParts paths
    let some (md, _) := parts.back?
      | throw (IO.userError s!"missing module data for {module}")
    unless md.constNames.size == md.constants.size do
      throw (IO.userError s!"invalid declaration count for {module}")
    handle.putStrLn (Json.mkObj [
      ("module", toJson module), ("imports", toJson (md.imports.map (·.module.toString))),
      ("count", toJson md.constNames.size)]).compress
    for name in md.constNames, info in md.constants do
      let edges := direct info ++ family info
      let kind := if info.isTheorem then "theorem" else match info with
        | .axiomInfo _ => "axiom"
        | _ => "other"
      handle.putStrLn (Json.mkObj [("key", encodeName name), ("kind", toJson kind),
        ("typeHash", toJson (hash info.type).toNat), ("edges", .arr (edges.map encodeName))]).compress
    handle.putStrLn (Json.mkObj [("complete", toJson module)]).compress
    handle.flush
    pending := pending ++ (md.imports.map (·.module.toString)).reverse


unsafe def analyze (input output : String) : IO Unit := do
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile input))
  let modules ← IO.ofExcept (data.getObjValAs? (Array String) "modules")
  let targets ← IO.ofExcept (data.getObjValAs? (Array String) "targets")
  let walk ← IO.ofExcept (data.getObjValAs? Bool "walk")
  let env ← imported (modules.map String.toName)
  let mut statements := #[]
  for target in targets do
    let n := target.toName
    let some ci := env.find? n | throw (IO.userError s!"missing target {target}")
    -- The dependency audit compares a definition's whole body, not only its type.
    if let .axiomInfo _ := ci then throw (IO.userError s!"target is an axiom: {target}")
    let ((statement, axioms), _) ← (do
      let expression ← Meta.ppExpr ci.type
      let axioms ← collectAxioms n
      pure (expression.pretty, axioms)).run' |>.toIO
        {fileName := "<stage1>", fileMap := default,
          options := ({} : Options).setBool `pp.fullNames true |>.setBool `pp.universes true |>.setBool `pp.explicit true
            |>.setBool `pp.notation false} {env := env}
    let owner ← ownModule env n
    statements := statements.push <| Json.mkObj [("name", toJson target),
      ("module", toJson owner.toString), ("type", toJson statement),
      ("axioms", toJson (axioms.map Name.toString)),
      ("kind", toJson (if ci.isTheorem then "theorem" else "other"))]
  let mut seen : Std.HashSet Name := {}
  let mut owners := #[]
  let mut pending := if walk then targets.map String.toName else #[]
  while !pending.isEmpty do
    let n := pending.back!
    pending := pending.pop
    if seen.contains n then continue
    let some ci := env.find? n | throw (IO.userError s!"missing dependency {n}")
    let owner ← ownModule env n
    owners := owners.push (Json.mkObj [("key", encodeName n), ("module", toJson owner.toString)])
    seen := seen.insert n
    pending := pending ++ direct ci ++ family ci
  putJson output <| Json.mkObj [
    ("targets", .arr statements), ("cone", .arr (seen.toArray.map encodeName)), ("owners", .arr owners)]

partial def idents (s : Syntax) : Array String :=
  if s.isIdent then #[s.getId.eraseMacroScopes.toString]
  else s.getArgs.foldl (fun acc a => acc ++ idents a) #[]

partial def declarationKind (stx : Syntax) : String :=
  let k := stx.getKind.toString
  if k == "Lean.Parser.Command.declaration" then
    stx.getArgs.back?.map declarationKind |>.getD k
  else k

/-- Read the header of a source file and prepare to run its commands one after the other. -/
unsafe def opened (source modName setup : String) : IO (Parser.InputContext × Frontend.State) := do
  let input ← IO.FS.readFile source
  let ctx := Parser.mkInputContext input source
  let (header, ps, msgs) ← Parser.parseHeader ctx
  let json ← IO.ofExcept (Json.parse (← IO.FS.readFile setup))
  let cfg : ModuleSetup ← IO.ofExcept (fromJson? json)
  let opts := cfg.options.toOptions.setBool `Elab.async false
  unless cfg.name == modName.toName do throw (IO.userError "Lake module identity differs")
  for lib in cfg.dynlibs do Lean.loadDynlib lib
  let (base, msgs) ← processHeaderCore (header.raw.getPos?.getD 0)
    (cfg.imports?.getD (HeaderSyntax.imports header)) (cfg.isModule || HeaderSyntax.isModule header) opts msgs ctx
    (mainModule := cfg.name) (plugins := cfg.plugins) (package? := cfg.package?)
    (arts := cfg.importArts)
  if msgs.hasErrors then
    for m in msgs.toList do IO.eprintln (← m.toString)
    throw (IO.userError "module header failed")
  let initial := Command.mkState base msgs opts
  let initial := {initial with infoState := {initial.infoState with enabled := false}}
  return (ctx, {commandState := initial, parserState := ps, cmdPos := ps.pos})

/-- Which command made each declaration of a file, also the hidden ones that Lean makes for a proof. -/
unsafe def created (source modName setup output : String) : IO Unit := do
  let (ctx, start) ← opened source modName setup
  let mut state := start
  let mut seen : Std.HashSet Name := {}
  let mut rows := #[]
  let mut done := false
  while !done do
    let (last, next) ← (Frontend.processCommand {inputCtx := ctx}).run state
    let mut fresh := #[]
    for (name, _) in next.commandState.env.constants.map₂.toList do
      unless seen.contains name do
        seen := seen.insert name
        fresh := fresh.push name
    unless fresh.isEmpty do
      -- `cmdPos` is where the parser was before it read this command.
      rows := rows.push <| Json.mkObj [("start", toJson next.cmdPos.byteIdx),
        ("end", toJson next.parserState.pos.byteIdx), ("keys", .arr (fresh.map encodeName))]
    state := next
    done := last
  putJson output (.arr rows)

unsafe def commands (source modName setup output : String) : IO Unit := do
  let (ctx, start) ← opened source modName setup
  let (_, result) ← (Frontend.processCommands {inputCtx := ctx}).run start
  if result.commandState.messages.hasErrors then
    for m in result.commandState.messages.toList do IO.eprintln (← m.toString)
    throw (IO.userError "source inventory failed")
  let env := result.commandState.env
  let mut locations := #[]
  for (name, _) in env.constants.map₂.toList do
    let mut parent := name
    let mut range : Option DeclarationRanges := none
    while !parent.isAnonymous && range.isNone do
      range := declRangeExt.find? env parent
      parent := parent.getPrefix
    if let some ranges := range then
      let pos := (ctx.fileMap.ofPosition ranges.selectionRange.pos).byteIdx
      locations := locations.push (name, pos)
  let mut rows := #[]
  for cmd in result.commands do
    let start := (cmd.getPos?.getD 0).byteIdx
    let stop := (cmd.getTailPos?.getD 0).byteIdx
    if stop <= start then continue
    let names := locations.filterMap fun (n, p) => if start <= p && p < stop then some n else none
    rows := rows.push <| Json.mkObj [
      ("start", toJson start), ("end", toJson stop), ("kind", toJson (declarationKind cmd)),
      ("keys", .arr (names.map encodeName)), ("idents", toJson (idents cmd))]
  putJson output (.arr rows)

end Stage1

unsafe def main (args : List String) : IO Unit := do
  Lean.initSearchPath (← Lean.findSysroot)
  Lean.enableInitializersExecution
  match args with
  | ["closure", input, output] => Stage1.closure input output
  | ["index", input, output] => Stage1.index input output
  | ["analyze", input, output] => Stage1.analyze input output
  | ["stream", input, output] => Stage1.stream input output
  | ["commands", source, modName, setup, output] => Stage1.commands source modName setup output
  | ["created", source, modName, setup, output] => Stage1.created source modName setup output
  | _ => throw (IO.userError "expected index, analyze or commands")
