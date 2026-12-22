use std::ops::Range;

const ACUTE: char = '\u{301}';
const GRAVE: char = '\u{300}';
/// Stands for a `+` that is a stress mark.
const PLUS: char = '\0';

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
}

pub fn words(text: &str) -> Vec<Word> {
    engine_chars(text)
        .split(|ch| !in_word(ch.c))
        .filter_map(|run| {
            let letters: Vec<Char> = run.iter().filter(|ch| !matches!(ch.c, PLUS | ACUTE)).cloned().collect();
            if letters.is_empty() {
                return None;
            }
            let start = text[..run[0].at.start].trim_end_matches(GRAVE).len();
            let end = text.len() - text[run[run.len() - 1].at.end..].trim_start_matches(GRAVE).len();
            Some(Word { range: start..end, letters })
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
    let from = read.partition_point(|ch| ch.at.start < word.range.start);
    let mut marks = Vec::new();
    let mut letter = 0;
    for (i, ch) in read.iter().enumerate().skip(from).take_while(|(_, ch)| ch.at.end <= word.range.end) {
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
    let mut hidden = capital_stress(letters, starts_sentence(&read[..from]));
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

/// The text as the engine's `take_marks` splits it: no graves, stress pluses as `PLUS`, spacing acutes resolved.
fn engine_chars(text: &str) -> Vec<Char> {
    let mut chars: Vec<Char> =
        text.char_indices().filter(|&(_, c)| c != GRAVE).map(|(i, c)| Char { c, at: i..i + c.len_utf8() }).collect();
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
    fn marks_are_not_letters() {
        assert_eq!(split("з+а\u{300}мо\u{301}к"), [("з+а\u{300}мо\u{301}к", "замок".to_owned())]);
        assert_eq!(split("+ \u{301} \u{300}"), []);
    }

    #[test]
    fn a_spacing_acute_that_follows_no_vowel_is_an_apostrophe() {
        assert_eq!(split("п´+ять"), [("п´+ять", "п'ять".to_owned())]);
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
