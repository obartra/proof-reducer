import Lean.CoreM
import Lean.Replay
import Lake.Load.Manifest

open Lean

unsafe def readParts (module : String) : IO (Array (ModuleData × CompactedRegion)) := do
  let file ← findOLean module.toName
  let mut files := #[file]
  let server := OLeanLevel.server.adjustFileName file
  if ← server.pathExists then
    files := files.push server
    let privateFile := OLeanLevel.private.adjustFileName file
    if ← privateFile.pathExists then files := files.push privateFile
  readModuleDataParts files

def emit (out : IO.FS.Stream) (row : Json) : IO Unit := do
  out.putStrLn row.compress
  out.flush

def declarationRows (data : ModuleData) (base : Environment) : Array Json := Id.run do
  let mut rows := #[]
  for name in data.constNames, ci in data.constants do
    let action := if ci.isUnsafe then "stock-skip-unsafe" else if ci.isPartial then
      "stock-skip-partial" else match ci with
      | .ctorInfo _ => "stock-regenerated-constructor-comparison"
      | .recInfo _ => "stock-regenerated-recursor-comparison"
      | .thmInfo info => match base.find? name with
        | some (.thmInfo old) => if info.name == old.name && info.type == old.type &&
            info.levelParams == old.levelParams && info.all == old.all then
            "stock-duplicate-imported-statement" else "stock-kernel-replay"
        | _ => "stock-kernel-replay"
      | _ => "stock-kernel-replay"
    rows := rows.push <| Json.mkObj [
      ("name", toJson name.toString), ("type_hash", toJson (hash ci.type)),
      ("value_hash", toJson ((ci.value? (allowOpaque := true)).map hash)),
      ("action", toJson action)]
  return rows

unsafe def checkOne (module mode : String) (data : ModuleData) (base : Environment)
    (out : IO.FS.Stream) : IO Environment := do
  unless data.constNames.size == data.constants.size do
    throw <| IO.userError "constant arrays differ"
  let mut constants := {}
  for name in data.constNames, ci in data.constants do constants := constants.insert name ci
  emit out <| Json.mkObj [("event",toJson "declarations"),("module",toJson module),
    ("mode",toJson mode),("rows",.arr (declarationRows data base))]
  let start ← IO.monoMsNow
  let result ← base.replay constants
  emit out <| Json.mkObj [("event",toJson "checked"),("module",toJson module),
    ("check_ms",toJson ((← IO.monoMsNow)-start))]
  return result

unsafe def main (args : List String) : IO Unit := do
  initSearchPath (← findSysroot)
  let [request,output] := args | throw <| IO.userError "request and output required"
  let json ← IO.ofExcept <| Json.parse (← IO.FS.readFile request)
  let modules ← IO.ofExcept <| json.getObjValAs? (Array String) "modules"
  let mode ← IO.ofExcept <| json.getObjValAs? String "mode"
  unless #["stock","lifetime","shared"].contains mode do throw <| IO.userError "unknown mode"
  let out ← IO.FS.Stream.ofHandle <$> IO.FS.Handle.mk output .write
  let mut shared : Option (Environment × Array Import) := none
  for module in modules do
    emit out <| Json.mkObj [("event",toJson "begin"),("module",toJson module)]
    let start ← IO.monoMsNow
    let parts ← readParts module
    let some (data,_) := parts.back? | throw <| IO.userError "empty module parts"
    let some (first,_) := parts[0]? | throw <| IO.userError "empty module parts"
    let imports := first.imports
    emit out <| Json.mkObj [("event",toJson "module-data"),("module",toJson module),
      ("read_ms",toJson ((← IO.monoMsNow)-start))]
    let start ← IO.monoMsNow
    let base ← match shared with
      | some (env,expectedImports) => do
        unless imports == expectedImports do
          throw <| IO.userError "shared-prefix mode requires exactly equal import records"
        pure env
      | none => do
        let (_,state) ← importModulesCore imports |>.run
        finalizeImport state imports {} 0 (mode != "stock") false (isModule := true)
    emit out <| Json.mkObj [("event",toJson "imports"),("module",toJson module),
      ("load_ms",toJson ((← IO.monoMsNow)-start)),
      ("closure_modules",toJson base.header.moduleNames.size)]
    let start ← if mode == "stock" then do
      let result ← checkOne module mode data base out
      let start ← IO.monoMsNow
      result.freeRegions
      pure start
    else do
      discard <| checkOne module mode data base out
      let start ← IO.monoMsNow
      if mode == "shared" then shared := some (base,imports)
      pure start
    emit out <| Json.mkObj [("event",toJson "complete"),("module",toJson module),
      ("cleanup_ms",toJson ((← IO.monoMsNow)-start)),
      ("memory_policy",toJson (if mode == "stock" then "stock-explicit-free" else "process-lifetime"))]
  -- Persistent imported objects are reclaimed by process exit, as in the
  -- existing archive audit helper. Only the stock kernel replay API is used.
