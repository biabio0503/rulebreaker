import Foundation
import FoundationModels

@Generable
struct Clause: Codable {
    @Guide(description: "One exact unchanged sentence from the input (same language, letters and numbers).")
    var source: String
    @Guide(description: "One grammatical English sentence from the supplied canonical language expressed using digits.")
    var rendering: String
}

@Generable
struct Translation: Codable {
    @Guide(description: "True only if all rules in the source can be expressed without adding information.")
    var complete: Bool
    var clauses: [Clause]
}

let text = String(decoding: FileHandle.standardInput.readDataToEndOfFile(), as: UTF8.self)
guard !text.isEmpty && text.count <= 4000 && SystemLanguageModel.default.isAvailable else {
    exit(2)
}
let instructions = """
Translate the complete input, English or Korean, into a controlled game language. Each English sentence below is an example of the permitted syntax. Substitute actual numbers/choices. Reuse the same canonical entity name in all sentences. Do not blindly copy the example amounts. Attach the original verbatim source sentence to each translated fact. If one source sentence contains two facts, produce two entries with the same source. For a stock of physical items the minimum is zero. Movement beyond a track boundary has no default policy.

For a single bounded integer use the word level:
Level ranges from 0 to 9.
Level starts at 3.
Raise level by 1 or 2.
Lower level by 2.
Reject moves outside the range.
Stop at the nearest boundary on an overshoot.
The game ends when level is exactly 5.
The game ends when level is at least 6.

For inventories use the same common object word and place in all clauses:
The tray holds 6 stones.
The jar holds 2 stones.
Remove 1 or 3 stones from the tray.
Transfer 2 stones from the jar to the tray.
The game ends when the tray is empty.
The player who takes the last stone wins.

For player turns use e.g. Two players take turns in order, starting with player one.
Never add a score, move or victory condition that the text does not give; do not replace a different rule with a superficially similar one. Rules not exactly expressible produce complete false.
"""
do {
    let session = LanguageModelSession(instructions: instructions)
    let result = try await session.respond(
        to: text, generating: Translation.self,
        options: GenerationOptions(sampling: .greedy, maximumResponseTokens: 850)
    )
    FileHandle.standardOutput.write(try JSONEncoder().encode(result.content))
} catch {
    FileHandle.standardError.write(Data("\(error.localizedDescription)\n".utf8))
    exit(2)
}
