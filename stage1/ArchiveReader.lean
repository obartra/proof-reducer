import Lean

open Lean

/-- Measurement only. Each module is deserialized independently; no environment
is imported, no initializer runs, and these bytes are not kernel evidence. -/
unsafe def main (args : List String) : IO Unit := do
  let [request, output] := args
    | throw (IO.userError "expected request and output")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile request))
  let rows ← IO.ofExcept (data.getArr?)
  if rows.size > 256 then throw (IO.userError "at most 256 modules per checkpoint")
  let handle ← IO.FS.Handle.mk output .write
  let stream := IO.FS.Stream.ofHandle handle
  let mut total := 0
  for row in rows do
    let name ← IO.ofExcept (row.getObjValAs? String "module")
    let path := System.FilePath.mk (← IO.ofExcept (row.getObjValAs? String "path"))
    let mut paths := #[path]
    for level in #[OLeanLevel.server, OLeanLevel.private] do
      let extra := level.adjustFileName path
      if ← extra.pathExists then paths := paths.push extra
    for part in paths do
      total := total + (← part.metadata).byteSize
    if total > 384 * 1024 * 1024 then
      throw (IO.userError "compiled batch exceeds 384 MiB; caller must split")
    let parts ← readModuleDataParts paths
    let some (md, _) := parts.back?
      | throw (IO.userError s!"missing compiled data: {name}")
    unless md.constNames.size == md.constants.size do
      throw (IO.userError s!"invalid constant count: {name}")
    stream.putStrLn (Json.mkObj [
      ("module", toJson name),
      ("imports", toJson (md.imports.map (·.module.toString))),
      ("compiled_records", toJson md.constNames.size)]).compress
  stream.flush
