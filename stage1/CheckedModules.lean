import Lean

open Lean

/-- List every module that one module imports, with its compiled files, and every
constant that more than one of them declares. Lean keeps one copy of such a theorem. -/
unsafe def main (args : List String) : IO Unit := do
  let [root, output] := args | throw (IO.userError "expected module and output")
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := root.toName}] {} (loadExts := false)
  let mut seen : Std.HashMap Name (Array Nat) := {}
  for data in env.header.moduleData, i in [0:env.header.moduleData.size] do
    for name in data.constNames do
      seen := seen.insert name ((seen.getD name #[]).push i)
  let mut shared : Std.HashSet (Array Nat) := {}
  for (_, modules) in seen do
    if modules.size > 1 then shared := shared.insert modules
  let mut rows := #[]
  for name in env.header.moduleNames do
    rows := rows.push <| toJson #[name.toString, (← findOLean name).toString]
  IO.FS.writeFile output <| (Json.mkObj [("modules", .arr rows),
    ("shared", toJson shared.toArray)]).compress
