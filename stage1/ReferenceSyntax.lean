import Lean

open Lean

/-- Parser only. Never invoke a source command elaborator or macro expansion. -/
partial def firstAtom (stx : Syntax) : Option String :=
  match stx with
  | .atom _ value => some value
  | .node _ _ args => args.findSome? firstAtom
  | _ => none

partial def syntaxNodes (stx : Syntax) (inValue : Bool := false)
    (inSignature : Bool := false) : Array Json := Id.run do
  let kind := stx.getKind.toString
  let inValue := inValue || kind == "Lean.Parser.Command.declValSimple" ||
    kind == "Lean.Parser.Command.declValEqns"
  let inSignature := inSignature || kind.endsWith ".declSig" || kind.endsWith ".optDeclSig"
  let mut result := #[]
  if let some atom := firstAtom stx then
    if let some start := stx.getPos? then
      if let some stop := stx.getTailPos? then
        result := result.push <| Json.mkObj [
          ("kind", toJson kind), ("atom", toJson atom),
          ("in_value", toJson inValue), ("in_signature", toJson inSignature),
          ("start", toJson start.byteIdx), ("end", toJson stop.byteIdx)]
  for arg in stx.getArgs do result := result ++ syntaxNodes arg inValue inSignature
  return result

unsafe def main (args : List String) : IO Unit := do
  let [input, output] := args | throw (IO.userError "expected request output")
  Lean.initSearchPath (← Lean.findSysroot)
  Lean.enableInitializersExecution
  let request ← IO.ofExcept <| Json.parse (← IO.FS.readFile input)
  let modules ← IO.ofExcept <| request.getObjValAs? (Array String) "modules"
  let env ← importModules (modules.map fun m => {module := m.toName}) {} (loadExts := true)
  let commands ← IO.ofExcept <| request.getObjValAs? (Array Json) "commands"
  let mut rows := #[]
  for command in commands do
    let id ← IO.ofExcept <| command.getObjValAs? Nat "id"
    let text ← IO.ofExcept <| command.getObjValAs? String "text"
    match Parser.runParserCategory env `command text with
    | .ok stx => rows := rows.push <| Json.mkObj [
        ("id", toJson id), ("parsed", toJson true), ("nodes", .arr (syntaxNodes stx))]
    | .error message => rows := rows.push <| Json.mkObj [
        ("id", toJson id), ("parsed", toJson false), ("error", toJson message)]
  IO.FS.writeFile output ((Json.arr rows).compress ++ "\n")
