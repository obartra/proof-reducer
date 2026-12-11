/-
Planning-only subtraction replay. The final source build, stock checker,
axiom audit, exact target statement diff and inventory gate remain mandatory.
Lean.Environment.replay is the same kernel operation used by leanchecker.
-/
import Lean
import Lean.Replay

open Lean

def decodeKey (value : Json) : Except String Name := do
  let parts ← value.getArr?
  parts.foldlM (init := Name.anonymous) fun name part => do
    match part with
    | .str s => pure <| .str name s
    | _ => pure <| .num name (← part.getNat?)

unsafe def main (args : List String) : IO Unit := do
  let [input, output] := args | throw (IO.userError "expected request output")
  initSearchPath (← findSysroot)
  let request ← IO.ofExcept <| Json.parse (← IO.FS.readFile input)
  let modules ← IO.ofExcept <| request.getObjValAs? (Array String) "modules"
  let keys ← IO.ofExcept <| request.getObjValAs? (Array Json) "removed"
  let anchors := (request.getObjValAs? (Array Json) "source_anchors").toOption.getD #[]
  let mut sourceNames : Std.HashSet Name := {}
  for key in anchors do sourceNames := sourceNames.insert (← IO.ofExcept <| decodeKey key)
  let mut removed : Std.HashSet Name := {}
  for key in keys do removed := removed.insert (← IO.ofExcept <| decodeKey key)
  let env ← importModules (modules.map fun m => {module := m.toName}) {} (loadExts := false)
  let mut localNames : Std.HashSet Name := {}
  let rootModules : Std.HashSet Name := modules.foldl (fun s m => s.insert m.toName) {}
  let mut externalModules : Std.HashSet Name := {}
  for module in modules do
    let some idx := env.header.moduleNames.idxOf? module.toName
      | throw (IO.userError s!"missing module {module}")
    for name in env.header.moduleData[idx]!.constNames do
      localNames := localNames.insert name
    for imp in env.header.moduleData[idx]!.imports do
      unless rootModules.contains imp.module do
        externalModules := externalModules.insert imp.module
  let mut remaining : Std.HashMap Name ConstantInfo := {}
  let mut declarations := #[]
  for (name, ci) in env.constants do
    if localNames.contains name then
      if !removed.contains name then
        remaining := remaining.insert name ci
        declarations := declarations.push <| Json.mkObj [
          ("name", toJson name.toString),
          ("kernel_checked", toJson (!ci.isUnsafe && !ci.isPartial)),
          ("type_hash", toJson (hash ci.type).toNat),
          ("value_hash", toJson ((ci.value? (allowOpaque := true)).map fun e => (hash e).toNat))]
  for name in removed do
    unless localNames.contains name do
      throw (IO.userError s!"planned removal is not a root-package constant: {name}")
  let seed ← importModules (externalModules.toArray.map fun m => {module := m}) {} (loadExts := false)
  -- An external module importing a removed/local definition would invalidate
  -- the seed boundary. Never let such a name be trusted as an imported fact.
  let mut sharedTheorems := #[]
  for name in localNames do
    if let some existing := seed.find? name then
      if removed.contains name || sourceNames.contains name then
        throw (IO.userError s!"external seed contains root-package source/removal: {name}")
      match existing, env.find? name with
      | .thmInfo old, some (.thmInfo current) =>
        -- Same duplicate-theorem condition as stock Environment.replay.
        -- These are imported generated realizations, not source anchors.
        unless old.name == current.name && old.type == current.type &&
            old.levelParams == current.levelParams && old.all == current.all do
          throw (IO.userError s!"external shared theorem differs: {name}")
        sharedTheorems := sharedTheorems.push name.toString
      | _, _ => throw (IO.userError s!"external seed contains root-package definition: {name}")
  let checked ← seed.replay remaining
  for name in removed do
    if (checked.find? name).isSome then
      throw (IO.userError s!"removed declaration reappeared during replay: {name}")
  IO.FS.writeFile output ((Json.mkObj [
    ("passed", toJson true), ("planning_only", toJson true),
    ("removed", toJson removed.size), ("declarations", .arr declarations),
    ("shared_imported_theorems", toJson sharedTheorems),
    ("protocol", toJson "Lean.Environment.replay; imported non-root context retained; unsafe/partial handling matches stock checker")]).compress ++ "\n")
