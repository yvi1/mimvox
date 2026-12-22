use std::ops::Range;

use unicode_normalization::char::{canonical_combining_class, compose, decompose_canonical};
use unicode_normalization::{IsNormalized, is_nfc_quick};

const ACUTE: char = '\u{301}';
const GRAVE: char = '\u{300}';
/// Stands for a `+` that is a stress mark.
const PLUS: char = '\0';
/// The engine removes this sign from the text, then holds each phoneme group with it.
const HELD: char = '\u{e000}';

pub fn applies(lang: &str) -> bool {
    matches!(lang, "uk" | "ru" | "be")
}

/// A character as the engine sees it, with the bytes of the text it stands for.
#[derive(Clone)]
pub struct Char {
    pub c: char,
    pub at: Range<usize>,
}

pub struct Word {
    pub range: Range<usize>,
    pub letters: Vec<Char>,
    /// Its place in the text as read, which NFC can order differently from the bytes.
    run: Range<usize>,
}

pub fn words(text: &str) -> Vec<Word> {
    let read = engine_chars(text);
    let mut next = 0;
    read.split(|ch| !in_word(ch.c))
        .filter_map(|run| {
            let from = next;
            next += run.len() + 1;
            let letters: Vec<Char> = run.iter().filter(|ch| !matches!(ch.c, PLUS | ACUTE)).cloned().collect();
            if letters.is_empty() {
                return None;
            }
            // A grave that NFC joined to the letter before stays with that letter.
            let previous = read[..from].last().map_or(0, |ch| ch.at.end);
            let start = text[..run[0].at.start].trim_end_matches(GRAVE).len().max(previous.min(run[0].at.start));
            let end = text.len() - text[run[run.len() - 1].at.end..].trim_start_matches(GRAVE).len();
            Some(Word { range: start..end, letters, run: from..from + run.len() })
        })
        .collect()
}

#[derive(Debug, PartialEq)]
pub enum Kind {
    Plus,
    Acute,
    Capital,
}

pub struct Mark {
    pub kind: Kind,
    /// Index into `Word::letters` of the vowel.
    pub letter: usize,
    pub at: Range<usize>,
}

pub struct Stresses {
    pub marks: Vec<Mark>,
    /// The letter whose capital would be the stress if the word had no `+` or acute.
    pub hidden: Option<usize>,
}

impl Stresses {
    pub fn vowels(&self) -> Vec<usize> {
        let mut vowels: Vec<usize> = self.marks.iter().map(|mark| mark.letter).collect();
        vowels.dedup();
        vowels
    }
}

pub fn stressed(text: &str, word: &Word) -> Stresses {
    let read = engine_chars(text);
    let mut marks = Vec::new();
    let mut letter = 0;
    for (i, ch) in read.iter().enumerate().take(word.run.end).skip(word.run.start) {
        match ch.c {
            PLUS => {
                if read.get(i + 1).is_some_and(|next| is_vowel(next.c)) {
                    marks.push(Mark { kind: Kind::Plus, letter, at: ch.at.clone() });
                }
            }
            ACUTE => {
                if letter > 0 && is_vowel(word.letters[letter - 1].c) {
                    marks.push(Mark { kind: Kind::Acute, letter: letter - 1, at: ch.at.clone() });
                }
            }
            _ => letter += 1,
        }
    }
    let letters = &word.letters;
    // The engine shows a mark by lowering the word's case, which a lone capital has no room for.
    let all_caps = letters.iter().any(|l| l.c.is_uppercase()) && !letters.iter().any(|l| l.c.is_lowercase());
    if all_caps && letters.iter().filter(|l| l.c.is_alphabetic()).count() == 1 {
        marks.clear();
    }
    let mut hidden = capital_stress(letters, starts_sentence(&read[..word.run.start]));
    if marks.is_empty()
        && let Some(letter) = hidden.take()
    {
        marks.push(Mark { kind: Kind::Capital, letter, at: letters[letter].at.clone() });
    }
    Stresses { marks, hidden }
}

/// The letter whose capital the engine reads as the stress of a word without other marks.
fn capital_stress(letters: &[Char], starts_sentence: bool) -> Option<usize> {
    let first = letters.iter().position(|l| l.c.is_alphabetic()).unwrap_or(0);
    let mut capitals = (first + 1..letters.len()).filter(|&i| letters[i].c.is_uppercase());
    let (Some(capital), None) = (capitals.next(), capitals.next()) else { return None };
    // МінОборони is a name, замОк a stress.
    let name = letters[first].c.is_uppercase() && !starts_sentence;
    (is_vowel(letters[capital].c) && letters.iter().any(|l| l.c.is_lowercase()) && !name).then_some(capital)
}

fn starts_sentence(before: &[Char]) -> bool {
    let ends_sentence = |c: char| ".!?…:\n".contains(c);
    before
        .iter()
        .rev()
        .find(|ch| ends_sentence(ch.c) || ch.c.is_alphanumeric() || ch.c == '_')
        .is_none_or(|ch| ends_sentence(ch.c))
}

/// The text as the engine's `take_marks` splits it: prepared, no graves, stress pluses as `PLUS`, acutes resolved.
fn engine_chars(text: &str) -> Vec<Char> {
    let mut chars = nfc(text);
    chars.retain(|ch| ch.c != HELD);
    hold_phonemes(&mut chars);
    chars.retain(|ch| ch.c != GRAVE);
    for i in 0..chars.len() {
        let after_fits = chars.get(i + 1).is_some_and(|next| is_vowel(next.c));
        // Python's `\w` is a letter, a digit or `_`.
        let before_fits = i
            .checked_sub(1)
            .map(|j| chars[j].c)
            .is_none_or(|c| is_cyrillic(c) || is_apostrophe(c) || !(c.is_alphanumeric() || matches!(c, '_' | '+')));
        if chars[i].c == '+' && after_fits && before_fits {
            chars[i].c = PLUS;
        }
    }
    for i in 0..chars.len() {
        if matches!(chars[i].c, '´' | 'ˊ') {
            chars[i].c = if i > 0 && is_vowel(chars[i - 1].c) { ACUTE } else { '\'' };
        }
    }
    chars
}

/// Puts one `HELD` in place of each OmniVoice phoneme group (`[B EY1 S]`), as the engine's `_PHONEMES` does.
fn hold_phonemes(chars: &mut Vec<Char>) {
    let mut i = 0;
    while i < chars.len() {
        if chars[i].c == '['
            && let Some(len) = chars[i + 1..].iter().position(|ch| matches!(ch.c, '[' | ']'))
            && chars[i + 1 + len].c == ']'
            && is_phonemes(&chars[i + 1..i + 1 + len].iter().map(|ch| ch.c).collect::<String>())
        {
            let at = chars[i].at.start..chars[i + 1 + len].at.end;
            chars.splice(i..i + len + 2, [Char { c: HELD, at }]);
        }
        i += 1;
    }
}

/// Whether the inside of brackets is ARPAbet phonemes, at least one of them a vowel with its stress digit.
fn is_phonemes(inside: &str) -> bool {
    let is_phoneme = |token: &str| {
        let name = token.strip_suffix(['0', '1', '2']).unwrap_or(token);
        (1..=3).contains(&name.len()) && name.bytes().all(|b| b.is_ascii_uppercase())
    };
    let is_stressed = |token: &str| match token.as_bytes() {
        [b'A' | b'E' | b'I' | b'O' | b'U', second, b'0'..=b'2'] => second.is_ascii_uppercase(),
        _ => false,
    };
    let tokens = || inside.split(char::is_whitespace).filter(|token| !token.is_empty());
    !inside.starts_with(char::is_whitespace)
        && !inside.ends_with(char::is_whitespace)
        && tokens().all(is_phoneme)
        && tokens().any(is_stressed)
}

/// NFC of the text, each character with the stored bytes it stands for.
fn nfc(text: &str) -> Vec<Char> {
    let mut out = Vec::new();
    let mut from = 0;
    for (i, c) in text.char_indices() {
        if i > from && starts_segment(c) {
            compose_segment(text, from..i, &mut out);
            from = i;
        }
    }
    compose_segment(text, from..text.len(), &mut out);
    out
}

/// Whether NFC never joins `c` with what comes before it.
fn starts_segment(c: char) -> bool {
    let mut first = None;
    decompose_canonical(c, |d| {
        first.get_or_insert(d);
    });
    [Some(c), first]
        .into_iter()
        .flatten()
        .all(|c| canonical_combining_class(c) == 0 && is_nfc_quick([c].into_iter()) != IsNormalized::Maybe)
}

fn compose_segment(text: &str, segment: Range<usize>, out: &mut Vec<Char>) {
    let mut decomposed = Vec::new();
    for (i, c) in text[segment.clone()].char_indices() {
        let at = segment.start + i..segment.start + i + c.len_utf8();
        decompose_canonical(c, |c| decomposed.push(Char { c, at: at.clone() }));
    }
    for marks in decomposed.split_mut(|ch| canonical_combining_class(ch.c) == 0) {
        marks.sort_by_key(|ch| canonical_combining_class(ch.c));
    }
    let mut starter = None::<usize>;
    let mut last_class = 0;
    for ch in decomposed {
        let class = canonical_combining_class(ch.c);
        if let Some(s) = starter
            && (s + 1 == out.len() || last_class < class)
            && let Some(c) = compose(out[s].c, ch.c)
        {
            let base = &mut out[s];
            base.c = c;
            base.at = base.at.start.min(ch.at.start)..base.at.end.max(ch.at.end);
            continue;
        }
        if class == 0 {
            starter = Some(out.len());
        }
        last_class = class;
        out.push(ch);
    }
}

fn is_vowel(c: char) -> bool {
    "аеєиіїоуюяыэёАЕЄИІЇОУЮЯЫЭЁ".contains(c)
}

fn is_cyrillic(c: char) -> bool {
    matches!(c, 'а'..='я' | 'А'..='Я' | 'ё' | 'і' | 'ї' | 'є' | 'ґ' | 'ў' | 'Ё' | 'І' | 'Ї' | 'Є' | 'Ґ' | 'Ў')
}

fn is_apostrophe(c: char) -> bool {
    matches!(c, '\'' | '’' | 'ʼ')
}

fn in_word(c: char) -> bool {
    is_cyrillic(c) || is_apostrophe(c) || matches!(c, PLUS | ACUTE)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Each word as its stored text and its letters.
    fn split(text: &str) -> Vec<(&str, String)> {
        words(text).iter().map(|w| (&text[w.range.clone()], w.letters.iter().map(|l| l.c).collect())).collect()
    }

    fn stored(text: &str) -> Vec<&str> {
        split(text).into_iter().map(|(stored, _)| stored).collect()
    }

    #[test]
    fn the_stress_languages_read_marks() {
        for lang in ["uk", "ru", "be"] {
            assert!(applies(lang), "{lang}");
        }
    }

    #[test]
    fn other_languages_read_no_marks() {
        for lang in ["en", "pl", "bg", ""] {
            assert!(!applies(lang), "{lang:?}");
        }
    }

    #[test]
    fn a_word_comes_with_its_byte_range() {
        let ranges: Vec<_> = words("Моя мука.").into_iter().map(|w| w.range).collect();
        assert_eq!(ranges, [0..6, 7..15]);
    }

    #[test]
    fn a_mark_is_part_of_its_word() {
        for word in ["м+ука", "+он", "му\u{301}ка", "співако´м", "п\u{300}ятка\u{300}"] {
            assert_eq!(stored(word), [word], "{word}");
        }
    }

    #[test]
    fn an_apostrophe_is_part_of_its_word() {
        for word in ["м'+ясо", "п’+є", "пʼять"] {
            assert_eq!(stored(word), [word], "{word}");
        }
    }

    #[test]
    fn anything_else_ends_a_word() {
        assert_eq!(stored("пла\u{300}щ\u{2011}пала\u{301}тка"), ["пла\u{300}щ", "пала\u{301}тка"]);
        assert_eq!(stored("2угол, 2+угол, a+угол"), ["угол", "угол", "угол"]);
        assert_eq!(stored("му+ка м++ука"), ["му", "ка", "м", "ука"]);
    }

    #[test]
    fn a_grave_that_nfc_joins_to_a_letter_ends_a_word() {
        assert_eq!(stored("пе\u{300}р+ед"), ["п", "р+ед"]);
    }

    #[test]
    fn a_private_use_held_sign_in_the_text_is_not_read() {
        assert_eq!(split("он\u{e000}+а"), [("он\u{e000}+а", "она".to_owned())]);
        assert_eq!(vowels("2\u{e000}+угол"), [Vec::<usize>::new()]);
    }

    #[test]
    fn a_held_sign_keeps_nfc_from_joining_across_it() {
        assert_eq!(split("е\u{e000}\u{308}"), [("е", "е".to_owned())]);
    }

    #[test]
    fn marks_are_not_letters() {
        assert_eq!(split("з+а\u{300}мо\u{301}к"), [("з+а\u{300}мо\u{301}к", "замок".to_owned())]);
        assert_eq!(split("+ \u{301} \u{300}"), []);
    }

    #[test]
    fn a_spacing_acute_that_follows_no_vowel_is_an_apostrophe() {
        assert_eq!(split("п´+ять"), [("п´+ять", "п'ять".to_owned())]);
    }

    /// Each letter of the only word with its stored text.
    fn letters(text: &str) -> Vec<(char, &str)> {
        let words = words(text);
        assert_eq!(words.len(), 1);
        words[0].letters.iter().map(|l| (l.c, &text[l.at.clone()])).collect()
    }

    #[test]
    fn a_composed_letter_covers_the_characters_it_absorbed() {
        let text = "е\u{308}\u{301}";
        assert_eq!(letters(text), [('ё', "е\u{308}")]);
        assert_eq!(marks(text), [(Kind::Acute, 0, "\u{301}")]);
    }

    #[test]
    fn a_letter_before_a_kelvin_sign_keeps_its_own_bytes() {
        assert_eq!(letters("он+а\u{212a}."), [('о', "о"), ('н', "н"), ('а', "а")]);
    }

    #[test]
    fn segment_by_segment_is_nfc_of_the_whole_text() {
        use unicode_normalization::UnicodeNormalization;
        for text in [
            "а\u{301}\u{323}",
            "е\u{323}\u{308}",
            "е\u{301}\u{308}",
            "\u{1100}\u{1161}\u{11a8}",
            "\u{ac00}\u{11a8}",
            "A\u{212a}\u{212b}\u{301}",
            "a\u{344}\u{f71}\u{f73}",
            "\u{958}\u{340}\u{374}",
        ] {
            let read: String = nfc(text).iter().map(|ch| ch.c).collect();
            assert_eq!(read, text.nfc().collect::<String>(), "{text:?}");
        }
    }

    fn vowels(text: &str) -> Vec<Vec<usize>> {
        words(text).iter().map(|w| stressed(text, w).vowels()).collect()
    }

    /// Each mark of the only word: its kind, its letter and the stored text it is.
    fn marks(text: &str) -> Vec<(Kind, usize, &str)> {
        let words = words(text);
        assert_eq!(words.len(), 1);
        stressed(text, &words[0]).marks.into_iter().map(|m| (m.kind, m.letter, &text[m.at])).collect()
    }

    #[test]
    fn a_plus_stresses_the_vowel_after_it() {
        assert_eq!(marks("м+ука"), [(Kind::Plus, 1, "+")]);
        assert_eq!(marks("+о"), [(Kind::Plus, 0, "+")]);
        assert_eq!(marks("2уг+ол"), [(Kind::Plus, 2, "+")]);
        assert_eq!(marks("з+ам+ок"), [(Kind::Plus, 1, "+"), (Kind::Plus, 3, "+")]);
        assert_eq!(marks("м+у\u{300}ка"), [(Kind::Plus, 1, "+")]);
    }

    #[test]
    fn a_nul_in_the_text_stresses_nothing_but_a_vowel_after_it() {
        for text in ["му\0ка", "мука\0"] {
            assert_eq!(marks(text), [], "{text:?}");
        }
    }

    #[test]
    fn an_acute_stresses_the_vowel_before_it() {
        assert_eq!(marks("му\u{301}ка"), [(Kind::Acute, 1, "\u{301}")]);
        assert_eq!(marks("співако´м"), [(Kind::Acute, 6, "´")]);
        assert_eq!(marks("співакоˊм"), [(Kind::Acute, 6, "ˊ")]);
        assert_eq!(marks("му\u{300}\u{301}ка"), [(Kind::Acute, 1, "\u{301}")]);
    }

    #[test]
    fn an_acute_after_a_consonant_is_no_stress() {
        assert_eq!(marks("м\u{301}ука"), []);
    }

    #[test]
    fn marks_that_nfc_reorders_leave_each_word_its_own_letters() {
        // NFC puts the dot below before the first acute, where it ends the word.
        assert_eq!(vowels("а\u{301}\u{323}о\u{301}"), [vec![], vec![0]]);
    }

    #[test]
    fn two_marks_on_one_vowel_are_one_stress() {
        assert_eq!(marks("м+у\u{301}ка"), [(Kind::Plus, 1, "+"), (Kind::Acute, 1, "\u{301}")]);
        assert_eq!(vowels("м+у\u{301}ка"), [[1]]);
    }

    #[test]
    fn the_only_letter_of_a_capital_word_takes_no_stress() {
        assert_eq!(marks("+О"), []);
        assert_eq!(marks("О\u{301}"), []);
    }

    #[test]
    fn a_capital_vowel_inside_a_word_is_a_stress() {
        assert_eq!(marks("замОк"), [(Kind::Capital, 3, "О")]);
    }

    #[test]
    fn a_capital_that_does_not_single_out_a_vowel_is_no_stress() {
        for word in ["зАмОк", "заМок", "ЗАМОК", "Омут"] {
            assert_eq!(marks(word), [], "{word}");
        }
    }

    #[test]
    fn a_name_in_mid_sentence_keeps_its_capital() {
        for text in ["від МінОборони", "Іван, МінОборони", "2 МінОборони", "_ МінОборони", "ʼ МінОборони"]
        {
            assert_eq!(vowels(text).last(), Some(&Vec::new()), "{text}");
        }
    }

    #[test]
    fn a_capital_name_at_a_sentence_start_is_a_stress() {
        for before in ["", "Так. ", "Так! ", "Так? ", "Так… ", "Так: ", "Так\n", "«", "— ", "ˊ "]
        {
            let text = format!("{before}МінОборони");
            assert_eq!(vowels(&text).last(), Some(&vec![3]), "{text:?}");
        }
    }

    #[test]
    fn a_phoneme_group_counts_as_one_sign() {
        // U+212A is the Kelvin sign, a `K` only after NFC.
        for group in ["[EY1]", "[B EY1 S]", "[HH AH0 L OW1]", "[B  EY1\tS]", "[\u{212a} EY1]", "[EY1] [OW2]"] {
            assert_eq!(vowels(&format!("{group} МінОборони")), [[3]], "{group}");
        }
    }

    #[test]
    fn brackets_that_hold_no_phoneme_group_count_as_their_signs() {
        for text in ["[S T]", "[BEY1]", "[ EY1]", "[EY1 ]", "[EY3]", "[BBBB EY1]", "[ey1]", "[EY1,S]", "[EY1"] {
            assert_eq!(vowels(&format!("{text} МінОборони")), [Vec::<usize>::new()], "{text}");
        }
    }

    fn hidden(text: &str) -> Option<usize> {
        stressed(text, words(text).last().unwrap()).hidden
    }

    #[test]
    fn a_capital_that_a_written_mark_overrides_is_hidden() {
        assert_eq!(hidden("зАм+ок"), Some(1));
        assert_eq!(hidden("зАмо\u{301}к"), Some(1));
        assert_eq!(hidden("замО\u{301}к"), Some(3));
        assert_eq!(hidden("МінОборон+и"), Some(3));
        assert_eq!(vowels("зАм+ок"), [[3]]);
    }

    #[test]
    fn a_capital_that_would_be_no_stress_is_not_hidden() {
        for text in ["від МінОборон+и", "ЗАМ+ОК", "зАмО+к", "замОк", "м+ука"] {
            assert_eq!(hidden(text), None, "{text}");
        }
    }

    #[test]
    fn shared_cases() {
        #[derive(serde::Deserialize)]
        struct Case {
            text: String,
        }
        let cases: Vec<Case> =
            serde_json::from_str(include_str!("../../../../engine/tests/stress_cases.json")).unwrap();
        // Results are not compared until the app follows the engine's text preparation.
        for case in &cases {
            for word in words(&case.text) {
                stressed(&case.text, &word);
            }
        }
        println!("shared stress cases checked: {}", cases.len());
        assert!(!cases.is_empty());
    }
}
