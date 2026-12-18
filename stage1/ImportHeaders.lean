import Lean

open Lean Elab

/-- Parse headers without loading the modules or executing their initializers.
Return explicit imports only, in source order, with UTF-8 byte ranges. -/
def importHeader (file : String) : IO Json := do
  let input ← IO.FS.readFile file
  let (header, _, msgs) ← Parser.parseHeader (Parser.mkInputContext input file)
  if msgs.hasErrors then throw (IO.userError s!"invalid import header in {file}")
  let explicit := HeaderSyntax.imports header false
  let nodes := header.raw[2].getArgs
  unless nodes.size == explicit.size do
    throw (IO.userError s!"unsupported header layout in {file}")
  let mut entries := #[]
  for node in nodes, item in explicit do
    unless node.getKind == ``Parser.Module.import do
      throw (IO.userError s!"unknown import syntax in {file}")
    let some start := node.getPos? | throw (IO.userError "missing import start")
    let some stop := node.getTailPos? | throw (IO.userError "missing import end")
    entries := entries.push <| Json.mkObj [
      ("name", toJson item.module.toString), ("exported", toJson item.isExported),
      ("meta", toJson item.isMeta), ("all", toJson item.importAll),
      ("start", toJson start.byteIdx), ("end", toJson stop.byteIdx)]
  return Json.mkObj [("file", toJson file), ("module", toJson (HeaderSyntax.isModule header)),
    ("prelude", toJson (!header.raw[1].isNone)), ("imports", .arr entries)]

def main (args : List String) : IO Unit := do
  let [request, output] := args | throw (IO.userError "expected request and output")
  let json ← IO.ofExcept <| Json.parse (← IO.FS.readFile request)
  let files ← IO.ofExcept <| fromJson? (α := Array String) json
  let rows ← files.mapM importHeader
  IO.FS.writeFile output ((Json.arr rows).compress ++ "\n")
