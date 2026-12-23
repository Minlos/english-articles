import Foundation
import NaturalLanguage
let tagger = NLTagger(tagSchemes: [.lexicalClass])
while let text = readLine() {
    autoreleasepool {
        tagger.string = text
        let range = text.startIndex..<text.endIndex
        tagger.setLanguage(.english, range: range)
        var nouns = 0, pronouns = 0
        tagger.enumerateTags(in: range, unit: .word, scheme: .lexicalClass, options: [.omitWhitespace,.omitPunctuation]) { tag, span in
            if tag == .noun { nouns += 1 }
            if tag == .pronoun { pronouns += 1 }
            return true
        }
        print("\(nouns) \(pronouns) \(NLLanguageRecognizer.dominantLanguage(for: text)?.rawValue ?? "unknown")")
        fflush(stdout)
    }
}
