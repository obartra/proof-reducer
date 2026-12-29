import Lean

open Lean

def sameProof : ConstantInfo → ConstantInfo → Bool
  | .thmInfo a, .thmInfo b => a.levelParams == b.levelParams && a.type == b.type && a.value == b.value
  | _, _ => false

/-- List every module that one module imports, with its compiled files, and every
constant that more than one of them declares. Lean keeps one copy of such a theorem.
`other` lists the modules whose copy differs from the one that Lean keeps. -/
unsafe def main (args : List String) : IO Unit := do
  let [root, output] := args | throw (IO.userError "expected module and output")
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := root.toName}] {} (loadExts := false)
  let mut seen : Std.HashMap Name (Array Nat) := {}
  for data in env.header.moduleData, i in [0:env.header.moduleData.size] do
    for name in data.constNames do
      seen := seen.insert name ((seen.getD name #[]).push i)
  let mut shared : Std.HashSet (Array Nat) := {}
  let mut different : Std.HashMap Name (Array Nat) := {}
  for (name, modules) in seen do
    if modules.size > 1 then
      shared := shared.insert modules
      different := different.insert name #[]
  for data in env.header.moduleData, i in [0:env.header.moduleData.size] do
    unless data.constNames.size == data.constants.size do
      throw (IO.userError s!"invalid declaration count in {env.header.moduleNames[i]!}")
    for name in data.constNames, copy in data.constants do
      if let some others := different[name]? then
        let some kept := env.find? name | throw (IO.userError s!"missing declaration {name}")
        unless sameProof kept copy do different := different.insert name (others.push i)
  let mut copies : Std.HashSet (Array Nat × Array Nat) := {}
  for (name, others) in different do
    unless others.isEmpty do copies := copies.insert (seen.getD name #[], others)
  let mut rows := #[]
  for name in env.header.moduleNames do
    rows := rows.push <| toJson #[name.toString, (← findOLean name).toString]
  IO.FS.writeFile output <| (Json.mkObj [("modules", .arr rows),
    ("shared", toJson shared.toArray),
    ("different", .arr (copies.toArray.map fun (all, other) =>
      Json.mkObj [("modules", toJson all), ("other", toJson other)]))]).compress
