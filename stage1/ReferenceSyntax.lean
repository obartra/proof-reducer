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

partial def firstIdent (stx : Syntax) : Option Syntax :=
  if stx.isIdent then some stx else stx.getArgs.findSome? firstIdent

/-- Binder selectors only. No guessed scope or identifier-use resolution. -/
partial def binderSites (stx : Syntax) : Array Json := Id.run do
  let mut result := #[]
  if stx.getKind == ``Parser.Term.letId then
    if let some ident := firstIdent stx then
      if let some start := ident.getPos? then
        if let some stop := ident.getTailPos? then
          result := result.push <| Json.mkObj [
            ("kind", toJson "Lean.Parser.Term.letId"),
            ("name", toJson ident.getId.toString),
            ("start", toJson start.byteIdx), ("end", toJson stop.byteIdx)]
  for arg in stx.getArgs do result := result ++ binderSites arg
  return result

/-- Preserve the actual parent-child relationship. A flattened list of syntax
nodes cannot distinguish a wrapper from a similar command inside a proof. -/
partial def wrapperChain (cmd : Syntax) : Option (Array Json) := do
  let start ← cmd.getPos?
  let stop ← cmd.getTailPos?
  let span := Json.mkObj [("kind", toJson cmd.getKind.toString),
    ("start", toJson start.byteIdx), ("end", toJson stop.byteIdx)]
  if cmd.getKind != `Lean.Parser.Command.in then
    return #[span]
  let #[head, sep, body] := cmd.getArgs | none
  guard (sep.isAtom && sep.getAtomVal == "in")
  guard ([`Lean.Parser.Command.open, `Lean.Parser.Command.omit, `Lean.Parser.Command.include,
          `Lean.Parser.Command.variable, `Lean.Parser.Command.set_option].contains head.getKind)
  let headStart ← head.getPos?
  let headStop ← head.getTailPos?
  let sepStart ← sep.getPos?
  let sepStop ← sep.getTailPos?
  let bodyStart ← body.getPos?
  let bodyStop ← body.getTailPos?
  guard (headStart == start && headStop.byteIdx <= sepStart.byteIdx &&
    sepStop.byteIdx <= bodyStart.byteIdx && bodyStop == stop)
  let rest ← wrapperChain body
  return #[Json.mkObj [("kind", toJson head.getKind.toString),
    ("start", toJson start.byteIdx), ("end", toJson stop.byteIdx),
    ("head_end", toJson headStop.byteIdx), ("in_start", toJson sepStart.byteIdx),
    ("in_end", toJson sepStop.byteIdx)]] ++ rest

def mutualEvidence (stx : Syntax) : List (String × Json) := Id.run do
  unless stx.getKind == `Lean.Parser.Command.mutual do return []
  let #[opener, members, closer] := stx.getArgs | return []
  unless opener.getAtomVal == "mutual" && closer.getAtomVal == "end" do return []
  let mut ranges := #[]
  for member in members.getArgs do
    let some start := member.getPos? | return []
    let some stop := member.getTailPos? | return []
    ranges := ranges.push (toJson #[start.byteIdx, stop.byteIdx])
  return [("mutual_members", .arr ranges)]

def wrapperEvidence (stx : Syntax) : List (String × Json) :=
  if stx.getKind == `Lean.Parser.Command.in then
    [("wrapper_chain", .arr ((wrapperChain stx).getD #[]))]
  else []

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
    -- Opening an imported namespace activates its scoped parser entries too.
    -- These names come from the immutable source prefix; no command is
    -- elaborated and no macro is expanded to restore that parsing context.
    let scopes := (command.getObjValAs? (Array String) "parser_scopes").toOption.getD #[]
    let scopedEnv := scopes.foldl (fun e n => Parser.parserExtension.activateScoped e n.toName) env
    match Parser.runParserCategory scopedEnv `command text with
    | .ok stx => rows := rows.push <| Json.mkObj <| mutualEvidence stx ++ wrapperEvidence stx ++ [
        ("id", toJson id), ("parsed", toJson true), ("nodes", .arr (syntaxNodes stx)),
        ("bindings", .arr (binderSites stx))]
    | .error message => rows := rows.push <| Json.mkObj [
        ("id", toJson id), ("parsed", toJson false), ("error", toJson message)]
  IO.FS.writeFile output ((Json.arr rows).compress ++ "\n")
