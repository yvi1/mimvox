use std::ops::Range;
use std::rc::Rc;

use unicode_general_category::{GeneralCategory, get_general_category};
use unicode_normalization::char::{canonical_combining_class, compose, decompose_canonical};
use unicode_normalization::{IsNormalized, is_nfc_quick};

use crate::state::Platform;

const ACUTE: char = '\u{301}';
const GRAVE: char = '\u{300}';
/// Stands for a `+` that is a stress mark.
const PLUS: char = '\0';
/// The engine removes this sign from the text, then holds each phoneme group with it.
const HELD: char = '\u{e000}';
/// Stored characters that are read as a grave, which is dropped, or not at all. NFC makes U+0340 a U+0300.
const UNREAD: [char; 3] = [GRAVE, '\u{340}', HELD];
/// `PIECE` of the engine's `omnivoice_text.py`, in characters.
const PIECE: usize = 2000;

pub fn applies(lang: &str) -> bool {
    matches!(lang, "uk" | "ru" | "be")
}

/// The stress shortcut as the tooltip names it.
pub fn stress_keys(platform: Platform) -> &'static str {
    match platform {
        Platform::MacOs => "Cmd+'",
        Platform::Other => "Ctrl+'",
    }
}

/// A character as the engine sees it, with the bytes of the text it stands for.
#[derive(Clone)]
pub struct Char {
    pub c: char,
    pub at: Range<usize>,
    /// Not the first character read from its stored one, as the acute of U+0344 is not.
    later: bool,
}

pub struct Word {
    pub range: Range<usize>,
    pub letters: Vec<Char>,
    /// The piece the engine reads the word in, as read; all its words share it.
    read: Rc<[Char]>,
    /// Its place there, which NFC can order differently from the bytes.
    run: Range<usize>,
}

pub fn words(text: &str) -> Vec<Word> {
    pieces(text).into_iter().flat_map(|piece| piece_words(text, piece)).collect()
}

fn piece_words(text: &str, piece: Range<usize>) -> Vec<Word> {
    let read: Rc<[Char]> = engine_chars(text, piece.clone()).into();
    let mut next = 0;
    // Where the previous word ends.
    let mut taken = piece.start;
    read.split(|ch| !in_word(ch.c))
        .filter_map(|run| {
            let from = next;
            next += run.len() + 1;
            let letters: Vec<Char> = run.iter().filter(|ch| !matches!(ch.c, PLUS | ACUTE)).cloned().collect();
            if letters.is_empty() {
                return None;
            }
            // A stored character read in two places stays with the first, so that no two words share it.
            let mut own = run.iter().filter(|ch| !ch.later);
            let first = own.next()?;
            let (from_byte, to_byte) = (first.at.start, own.next_back().unwrap_or(first).at.end);
            // A grave that NFC joined to the letter before stays with that letter.
            let previous = read[..from].last().map_or(0, |ch| ch.at.end);
            // The word takes the graves on both its sides, up to the farthest one.
            let before = &text[text[..from_byte].trim_end_matches(UNREAD).len()..from_byte];
            let after = &text[to_byte..text.len() - text[to_byte..].trim_start_matches(UNREAD).len()];
            let start = (from_byte - before.trim_start_matches(HELD).len()).max(previous.max(taken).min(from_byte));
            let end = to_byte + after.trim_end_matches(HELD).len();
            taken = end;
            Some(Word { range: start..end, letters, read: Rc::clone(&read), run: from..from + run.len() })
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
    /// What a `+` or an acute leaves at `at` when it goes: a stored U+0344 also holds a diaeresis.
    pub rest: &'static str,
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

pub fn stressed(word: &Word) -> Stresses {
    let read = &word.read;
    let mut marks = Vec::new();
    let mut letter = 0;
    for (i, ch) in read.iter().enumerate().take(word.run.end).skip(word.run.start) {
        match ch.c {
            PLUS => {
                if read.get(i + 1).is_some_and(|next| is_vowel(next.c)) {
                    marks.push(Mark { kind: Kind::Plus, letter, at: ch.at.clone(), rest: "" });
                }
            }
            ACUTE => {
                if letter > 0 && is_vowel(word.letters[letter - 1].c) {
                    // Only U+0344 holds an acute after something else: the diaeresis NFC joined to the letter.
                    let rest = if ch.later { "\u{308}" } else { "" };
                    marks.push(Mark { kind: Kind::Acute, letter: letter - 1, at: ch.at.clone(), rest });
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
        marks.push(Mark { kind: Kind::Capital, letter, at: letters[letter].at.clone(), rest: "" });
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

/// The engine's `_SENTENCE_START`, which `take_marks` lets look back 20 characters.
fn starts_sentence(before: &[Char]) -> bool {
    let ends_sentence = |c: char| ".!?…:\n".contains(c);
    before
        .iter()
        .rev()
        .take(20)
        .find(|ch| ends_sentence(ch.c) || is_word(ch.c))
        .map_or(before.len() <= 20, |ch| ends_sentence(ch.c))
}

/// Python's `\w`, by general category: std's predicates also take some marks and symbols.
fn is_word(c: char) -> bool {
    c == '_' || is_letter(c) || get_general_category(c) == GeneralCategory::DecimalNumber
}

/// Python's `[^\W\d_]`: a letter, or a number that is not a decimal digit.
fn is_letter(c: char) -> bool {
    use GeneralCategory::*;
    matches!(
        get_general_category(c),
        UppercaseLetter | LowercaseLetter | TitlecaseLetter | ModifierLetter | OtherLetter | LetterNumber | OtherNumber
    )
}

/// Python's whitespace, which `strip()` and `\s` use, also has U+001C to U+001F.
fn is_space(c: char) -> bool {
    c.is_whitespace() || matches!(c, '\u{1c}'..='\u{1f}')
}

/// The bytes the engine reads one by one: Generate's trim, then whole sentences up to `PIECE`, as `_pieces` cuts them.
fn pieces(text: &str) -> Vec<Range<usize>> {
    let start = text.len() - text.trim_start_matches(is_space).len();
    let end = start + text[start..].trim_end_matches(is_space).len();
    let mut pieces = Vec::new();
    // Where the current piece and its last sentence begin, as byte and character offsets.
    let (mut piece, mut sentence) = ((start, 0), (start, 0));
    let mut before = [' '; 2];
    let chars = text[start..end].char_indices().map(|(i, c)| (start + i, Some(c))).chain([(end, None)]);
    for (n, (at, c)) in chars.enumerate() {
        if c.is_none_or(|c| ".!?…".contains(before[0]) && is_space(before[1]) && is_letter(c)) {
            if sentence.1 > piece.1 && n - piece.1 > PIECE {
                pieces.push(piece.0..sentence.0);
                piece = sentence;
            }
            sentence = (at, n);
        }
        if let Some(c) = c {
            before = [before[1], c];
        }
    }
    pieces.push(piece.0..end);
    pieces
}

/// A piece as the engine's `take_marks` splits it: prepared, no graves, stress pluses as `PLUS`, acutes resolved.
fn engine_chars(text: &str, piece: Range<usize>) -> Vec<Char> {
    let mut chars = nfc(&text[piece.clone()]);
    for ch in &mut chars {
        ch.at = ch.at.start + piece.start..ch.at.end + piece.start;
    }
    chars.retain(|ch| ch.c != HELD);
    chars = hold_phonemes(&chars);
    chars.retain(|ch| ch.c != GRAVE);
    for i in 0..chars.len() {
        let after_fits = chars.get(i + 1).is_some_and(|next| is_vowel(next.c));
        let before_fits = i
            .checked_sub(1)
            .map(|j| chars[j].c)
            .is_none_or(|c| is_cyrillic(c) || is_apostrophe(c) || !(is_word(c) || c == '+'));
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
fn hold_phonemes(chars: &[Char]) -> Vec<Char> {
    let mut held = Vec::with_capacity(chars.len());
    let mut i = 0;
    while i < chars.len() {
        if chars[i].c == '['
            && let Some(len) = chars[i + 1..].iter().position(|ch| matches!(ch.c, '[' | ']'))
            && chars[i + 1 + len].c == ']'
            && is_phonemes(&chars[i + 1..i + 1 + len].iter().map(|ch| ch.c).collect::<String>())
        {
            let at = chars[i].at.start..chars[i + 1 + len].at.end;
            held.push(Char { c: HELD, at, later: false });
            i += len + 2;
        } else {
            held.push(chars[i].clone());
            i += 1;
        }
    }
    held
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
    let tokens = || inside.split(is_space).filter(|token| !token.is_empty());
    !inside.starts_with(is_space)
        && !inside.ends_with(is_space)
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
        let mut later = false;
        decompose_canonical(c, |c| {
            decomposed.push(Char { c, at: at.clone(), later });
            later = true;
        });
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
    fn the_stress_shortcut_is_named_with_ctrl_off_macos() {
        assert_eq!(stress_keys(Platform::Other), "Ctrl+'");
    }

    #[test]
    fn the_stress_shortcut_is_named_with_cmd_on_macos() {
        assert_eq!(stress_keys(Platform::MacOs), "Cmd+'");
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
    fn a_grave_stays_with_its_word_however_it_is_stored() {
        for word in ["а\u{340}", "а\u{e000}\u{300}", "а\u{300}\u{e000}\u{340}", "\u{340}а", "\u{300}\u{e000}а"] {
            assert_eq!(stored(word), [word], "{word:?}");
        }
    }

    #[test]
    fn a_held_sign_with_no_grave_beyond_it_is_outside_the_word() {
        assert_eq!(stored("\u{e000}а\u{e000} \u{e000}б\u{300}\u{e000}"), ["а", "б\u{300}"]);
    }

    #[test]
    fn a_grave_that_nfc_joined_to_a_letter_stays_outside_the_next_word() {
        assert_eq!(stored("пе\u{340}р"), ["п", "р"]);
    }

    #[test]
    fn a_grave_that_two_words_reach_goes_to_the_first() {
        // NFC joins the diaeresis across the dot below, which ends the word.
        for grave in ['\u{300}', '\u{340}'] {
            let first = format!("е\u{323}\u{308}{grave}");
            assert_eq!(stored(&format!("{first}е")), [first.as_str(), "е"], "{grave:?}");
        }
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

    /// The stored text with every mark of its words taken out.
    fn unmarked(text: &str) -> String {
        let marks: Vec<Mark> = words(text).iter().flat_map(|w| stressed(w).marks).collect();
        let mut out = text.to_owned();
        for mark in marks.iter().rev() {
            out.replace_range(mark.at.clone(), mark.rest);
        }
        out
    }

    #[test]
    fn a_mark_that_goes_leaves_the_rest_of_its_stored_character() {
        for (text, left) in [("е\u{344}лка", "е\u{308}лка"), ("Укра+і\u{344}", "Укра+і\u{308}")] {
            let left = left.replace('+', "");
            assert_eq!(unmarked(text), left, "{text:?}");
        }
    }

    #[test]
    fn a_stored_character_read_in_two_words_belongs_to_the_first() {
        assert_eq!(stored("е\u{344}\u{323}а"), ["е\u{344}", "а"]);
    }

    #[test]
    fn a_stored_character_that_also_ends_a_word_is_outside_the_next() {
        assert_eq!(stored("я\u{344}мука"), ["я", "мука"]);
        assert_eq!(stored("á\u{323}а"), ["а"]);
    }

    #[test]
    fn no_two_words_share_stored_bytes() {
        let signs = [
            'е', 'я', 'ѓ', 'á', '+', ' ', '[', '\u{301}', '\u{300}', '\u{308}', '\u{323}', '\u{340}', '\u{344}',
            '\u{345}', '\u{e000}',
        ];
        let mut texts = vec![String::new()];
        for _ in 0..4 {
            texts = texts.iter().flat_map(|text| signs.map(|sign| format!("{text}{sign}"))).collect();
            for text in &texts {
                let ranges: Vec<_> = words(text).into_iter().map(|w| w.range).collect();
                assert!(ranges.iter().all(|r| text.get(r.clone()).is_some()), "{text:?} {ranges:?}");
                assert!(ranges.windows(2).all(|pair| pair[0].end <= pair[1].start), "{text:?} {ranges:?}");
            }
        }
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
        words(text).iter().map(|w| stressed(w).vowels()).collect()
    }

    /// Each mark of the only word: its kind, its letter and the stored text it is.
    fn marks(text: &str) -> Vec<(Kind, usize, &str)> {
        let words = words(text);
        assert_eq!(words.len(), 1);
        stressed(&words[0]).marks.into_iter().map(|m| (m.kind, m.letter, &text[m.at])).collect()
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
    fn a_written_mark_wins_over_a_capital() {
        assert_eq!(marks("зАм+ок"), [(Kind::Plus, 3, "+")]);
        assert_eq!(marks("зАмо\u{301}к"), [(Kind::Acute, 3, "\u{301}")]);
    }

    #[test]
    fn an_all_caps_word_reads_a_written_mark() {
        assert_eq!(marks("ЗАМ+ОК"), [(Kind::Plus, 3, "+")]);
        assert_eq!(marks("ЗАМО\u{301}К"), [(Kind::Acute, 3, "\u{301}")]);
    }

    #[test]
    fn a_grave_is_no_stress() {
        assert_eq!(marks("за\u{300}мок"), []);
    }

    #[test]
    fn an_apostrophe_does_not_count_as_the_first_letter() {
        assert_eq!(marks("'Омут"), []);
    }

    #[test]
    fn a_plus_after_an_apostrophe_is_a_stress() {
        for word in ["м'+ясо", "м’+ясо", "мʼ+ясо"] {
            assert_eq!(marks(word), [(Kind::Plus, 2, "+")], "{word}");
        }
    }

    #[test]
    fn each_side_of_a_non_breaking_hyphen_has_its_own_stress() {
        assert_eq!(vowels("з+амок\u{2011}пала\u{301}тка"), [[1], [3]]);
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
    fn a_sentence_start_is_looked_for_20_characters_back() {
        for (before, stressed) in [("", 20), (".", 19)] {
            let near = format!("{before}{}МінОборони", "—".repeat(stressed));
            let far = format!("{before}{}МінОборони", "—".repeat(stressed + 1));
            assert_eq!(vowels(&near), [[3]], "{near}");
            assert_eq!(vowels(&far), [Vec::<usize>::new()], "{far}");
        }
    }

    #[test]
    fn outer_spaces_are_left_out_of_the_look_back() {
        let text = format!("{}МінОборони ", " \t\u{a0}".repeat(7));
        assert_eq!(vowels(&text), [[3]]);
        assert_eq!(stored(&text), ["МінОборони"]);
    }

    #[test]
    fn outer_separators_that_python_strips_are_left_out() {
        for separator in ['\u{1c}', '\u{1d}', '\u{1e}', '\u{1f}'] {
            let text = format!("{}МінОборони", String::from(separator).repeat(21));
            assert_eq!(vowels(&text), [[3]], "{separator:?}");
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
    fn a_separator_that_python_reads_as_space_parts_phonemes() {
        for separator in ['\u{1c}', '\u{1d}', '\u{1e}', '\u{1f}'] {
            let text = format!("[B{separator}EY1] МінОборони");
            assert_eq!(vowels(&text), [[3]], "{separator:?}");
        }
    }

    #[test]
    fn brackets_that_hold_no_phoneme_group_count_as_their_signs() {
        for text in ["[S T]", "[BEY1]", "[ EY1]", "[EY1 ]", "[EY3]", "[BBBB EY1]", "[ey1]", "[EY1,S]", "[EY1"] {
            assert_eq!(vowels(&format!("{text} МінОборони")), [Vec::<usize>::new()], "{text}");
        }
    }

    /// A first sentence, then a name that is stressed only if the engine starts a piece at the `ˊ`.
    fn before_a_name(first: usize, end: &str) -> String {
        format!("{}{end}ˊ{} МінОборони.", "м".repeat(first), " —".repeat(9))
    }

    /// The stressed vowels of the name `before_a_name` puts last.
    fn name_vowels(text: &str) -> Vec<usize> {
        vowels(text).pop().unwrap()
    }

    #[test]
    fn a_text_over_2000_characters_is_cut_between_sentences() {
        assert_eq!(name_vowels(&before_a_name(1968, ". ")), [3]);
    }

    #[test]
    fn a_text_of_2000_characters_is_read_whole() {
        assert_eq!(name_vowels(&before_a_name(1967, ". ")), Vec::<usize>::new());
    }

    #[test]
    fn a_piece_is_cut_after_a_sentence_end_before_a_space() {
        for end in [". ", "! ", "? ", "… ", ".\n", ".\u{1c}"] {
            assert_eq!(name_vowels(&before_a_name(2000, end)), [3], "{end:?}");
        }
    }

    #[test]
    fn a_piece_is_not_cut_inside_a_sentence() {
        for end in [": ", "; ", ".", " "] {
            assert_eq!(name_vowels(&before_a_name(2000, end)), Vec::<usize>::new(), "{end:?}");
        }
    }

    #[test]
    fn a_piece_is_not_cut_before_a_sign() {
        let text = format!("{}. {} МінОборони", "м".repeat(2000), "—".repeat(19));
        assert_eq!(name_vowels(&text), Vec::<usize>::new());
    }

    #[test]
    fn a_piece_takes_every_sentence_that_fits() {
        let after_a_long_sentence = before_a_name(1, ". ");
        for text in [
            format!("{after_a_long_sentence} {}.", "м".repeat(2000)),
            format!("{}. {after_a_long_sentence}", "м".repeat(2000)),
        ] {
            let words = words(&text);
            let name = words.iter().find(|w| w.letters.len() == 10).unwrap();
            assert_eq!(stressed(name).vowels(), Vec::<usize>::new());
        }
    }

    #[test]
    fn outer_spaces_do_not_count_toward_a_piece() {
        let text = format!("{}{}", " ".repeat(100), before_a_name(1967, ". "));
        assert_eq!(name_vowels(&text), Vec::<usize>::new());
    }

    #[test]
    fn a_word_in_a_later_piece_keeps_its_stored_bytes() {
        let text = format!("  {}. м+ука.", "м".repeat(2000));
        let words = words(&text);
        let word = words.last().unwrap();
        assert_eq!(&text[word.range.clone()], "м+ука");
        assert_eq!(&text[stressed(word).marks[0].at.clone()], "+");
    }

    #[test]
    fn a_circled_letter_does_not_hold_a_plus_back() {
        assert_eq!(vowels("ⓐ+он"), [[0]]);
    }

    #[test]
    fn a_circled_letter_is_passed_over_in_the_look_back() {
        assert_eq!(vowels("ⓐ МінОборони"), [[3]]);
    }

    #[test]
    fn a_superscript_digit_starts_a_piece() {
        let text = format!("{}. ². ˊ{}МінОборони.", "м".repeat(2000), "—".repeat(19));
        assert_eq!(name_vowels(&text), Vec::<usize>::new());
    }

    #[test]
    fn a_decimal_digit_starts_no_piece() {
        let text = format!("x{}. ٣. ˊ{}МінОборони.", " ".repeat(1996), "—".repeat(19));
        assert_eq!(name_vowels(&text), [3]);
    }

    #[test]
    fn every_code_point_is_classed_as_python_classes_it() {
        #[derive(serde::Deserialize)]
        struct Classes {
            fnv1a: String,
        }
        let engine: Classes =
            serde_json::from_str(include_str!("../../../../engine/tests/stress_classes.json")).unwrap();
        let digest = ('\0'..=char::MAX).fold(0xcbf2_9ce4_8422_2325_u64, |digest, c| {
            let flags = u8::from(is_word(c)) | u8::from(is_letter(c)) << 1 | u8::from(is_space(c)) << 2;
            (digest ^ u64::from(flags)).wrapping_mul(0x100_0000_01b3)
        });
        assert_eq!(format!("{digest:016x}"), engine.fnv1a);
    }

    /// Far above one pass over the text in a debug build, far below a pass per word or per phoneme group.
    fn in_linear_time(read: impl FnOnce()) {
        let started = std::time::Instant::now();
        read();
        let took = started.elapsed();
        assert!(took.as_secs() < 10, "{took:?}");
    }

    #[test]
    fn reading_every_word_prepares_the_text_once() {
        let text = "я ".repeat(4_000);
        in_linear_time(|| {
            for word in words(&text) {
                stressed(&word);
            }
        });
    }

    #[test]
    fn many_phoneme_groups_are_held_in_one_pass() {
        let text = format!("{} м+ука", "[EY1]".repeat(80_000));
        in_linear_time(|| assert_eq!(vowels(&text), [[1]]));
    }

    fn hidden(text: &str) -> Option<usize> {
        stressed(words(text).last().unwrap()).hidden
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
            kind: String,
            text: String,
            words: Vec<Expected>,
        }
        #[derive(serde::Deserialize, Debug, PartialEq)]
        struct Expected {
            word: String,
            stressed: Vec<usize>,
        }
        let cases: Vec<Case> =
            serde_json::from_str(include_str!("../../../../engine/tests/stress_cases.json")).unwrap();
        let read = |text: &str| -> Vec<Expected> {
            let lower = |w: &Word| w.letters.iter().map(|l| l.c).collect::<String>().to_lowercase();
            words(text).iter().map(|w| Expected { word: lower(w), stressed: stressed(w).vowels() }).collect()
        };
        let mismatches: Vec<String> = cases
            .iter()
            .filter_map(|case| {
                let found = read(&case.text);
                (found != case.words).then(|| format!("{}: read {found:?}, expected {:?}", case.kind, case.words))
            })
            .collect();
        println!("shared stress cases checked: {}", cases.len());
        assert!(!cases.is_empty());
        assert!(mismatches.is_empty(), "{}", mismatches.join("\n"));
    }
}
