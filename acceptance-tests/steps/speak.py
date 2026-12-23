"""Steps on the Speak screen: its language, its text box and what the text reaches."""

from behave import given, then, when

from pages.speak import (
    STRESS_NAME,
    action_line,
    guide_shortcut_line,
    is_stress_caption,
    stress_button_naming,
    word_stress_section,
)


@given("the app's language is English")
def app_language_is_english(context):
    context.speak.use_english()
    heading = context.speak.language_heading()
    assert heading == ["Language", "What the text is written in"], (
        f"the app is not in English: Style → Language is headed {heading}"
    )


@given("the Speak language is {language}")
def speak_language_is(context, language):
    context.speak.choose_language(language)
    shown = context.speak.language()
    assert shown == language, f"Speak shows {shown}, not {language}"


@given("the app runs on {platform}")
def app_runs_on(context, platform):
    context.speak.run_on(platform)
    # Only the stress button names a shortcut, and the specs name the platform before the language that brings it.
    if not context.speak.offers_stress_button():
        return
    keys = context.speak.stress_keys()
    named = context.speak.stress_button().label or ""
    assert named == stress_button_naming(keys), f"the app does not name its shortcut {keys} on {platform}: {named!r}"


@given("the keyboard layout is {layout}")
def keyboard_layout_is(context, layout):
    context.speak.use_layout(layout)


@given("Speak is in {mode} mode")
def speak_is_in_mode(context, mode):
    assert mode in ("Text", "Book"), f"Speak has no {mode} mode"
    context.speak.choose_mode(mode)
    shown = context.speak.mode()
    assert shown == mode, f"Speak is in {shown} mode, not {mode} mode"


@given("exact Ukrainian stress is off")
def exact_ukrainian_stress_is_off(context):
    context.speak.turn_off_exact_stress()
    assert not context.speak.reads_with_exact_stress(), "exact Ukrainian stress is still on: Speak reads with HolosTTS"


@given("exact Ukrainian stress is on")
def exact_ukrainian_stress_is_on(context):
    context.speak.turn_on_exact_stress()
    assert context.speak.reads_with_exact_stress(), "exact Ukrainian stress is not on: Speak reads with another model"


@given('the text box holds "{text}"')
def text_box_holds(context, text):
    context.speak.write(text)
    stored = context.speak.stored_text()
    assert stored == text, f'the text box holds "{stored}", not "{text}"'


def _select(context, start, end):
    context.speak.select(start, end)
    held = context.speak.selection()
    assert held == (start, end), f"the app has bytes {held[0]}..{held[1]} selected, not {start}..{end}"


@given('the caret is just before the {letter} of "{word}"')
def caret_is_just_before(context, letter, word):
    at = context.speak.find_letters(letter, word).start
    _select(context, at, at)


@given('the caret is just after the {letter} of "{word}"')
def caret_is_just_after(context, letter, word):
    at = context.speak.find_letters(letter, word).end
    _select(context, at, at)


@given("the caret is at the end of the text")
def caret_is_at_the_end(context):
    at = context.speak.end_of_text()
    _select(context, at, at)


@given('the {letter} of "{word}" is selected')
def letters_are_selected(context, letter, word):
    span = context.speak.find_letters(letter, word)
    _select(context, span.start, span.end)


@given("the keyboard focus is outside the text box")
def keyboard_focus_is_outside_the_text_box(context):
    context.speak.leave_text_box()
    assert not context.speak.text_box_has_focus(), "the text box still has the keyboard focus"


def _can_be_seen(button):
    assert button.can_be_seen, (
        f"nothing of the stress button can be seen: opacity {button.opacity}, visible area {button.visible}"
    )


# Exact texts, not a `{state}`, which would take all three.
@then("the stress button is shown")
def stress_button_is_shown(context):
    assert context.speak.has_stress_button(), "the text box head has no stress button"
    _can_be_seen(context.speak.stress_button())


@then("the stress button is hidden")
def stress_button_is_hidden(context):
    assert not context.speak.has_stress_button(), "the text box head shows the stress button"


@then("the stress button is greyed out")
def stress_button_is_greyed_out(context):
    button = context.speak.stress_button()
    _can_be_seen(button)
    assert button.disabled, "the stress button is not greyed out: the app has it enabled"
    assert not button.focusable, "the greyed-out stress button still takes the focus with Tab"
    assert button.opacity < 1, "the stress button is disabled but drawn like an enabled one"


@then('the stress hint reads "{caption}"')
def stress_hint_reads(context, caption):
    captions = context.speak.captions_under_language()
    shown = [c.text for c in captions]
    # The first caption under Language: the action line may follow it.
    assert shown[:1] == [caption], (
        f'the stress hint does not read "{caption}": under Style → Language the app writes {shown}'
    )
    assert captions[0].readable, f'the stress hint "{caption}" is cut short on the screen: {captions[0]}'
    stress = [c.text for c in context.speak.language_captions() if is_stress_caption(c.text)]
    assert stress == [caption], f"there is a second stress caption in the column of Style → Language: {stress}"


@then("no stress hint is shown")
def no_stress_hint_is_shown(context):
    assert context.speak.language_heading(), "Style → Language is not drawn"
    shown = [c.text for c in context.speak.language_captions()]
    assert not shown, f"a language without stress marks has no caption, but Style → Language writes {shown}"
    elsewhere = context.speak.stress_captions()
    assert not elsewhere, f"the window writes a stress caption: {elsewhere}"


def _action_line_reads(context, line):
    shown = [c.text for c in context.speak.language_captions()]
    below = context.speak.line_after_stress_caption()
    assert getattr(below, "text", None) == line, (
        f'the action line "{line}" does not stand right after the stress caption: under Style → Language the app '
        f"writes {shown}"
    )
    assert below.readable, f'the action line "{line}" is cut short on the screen: {below}'
    written = context.speak.action_line_mentions()
    assert written == [line], f"the window writes another action line or names the shortcut elsewhere: {written}"


@then('the action line names "{keys}"')
def action_line_names(context, keys):
    _action_line_reads(context, action_line(keys))


@then("the action line is shown")
def action_line_is_shown(context):
    _action_line_reads(context, action_line(context.speak.stress_keys()))


@then("no action line is shown")
def no_action_line_is_shown(context):
    assert context.speak.language_heading(), "Style → Language is not drawn"
    written = context.speak.action_line_mentions()
    assert not written, f"the window writes an action line or names the shortcut: {written}"
    others = context.speak.other_language_lines()
    assert not others, f"Style → Language writes more than the stress caption: {others}"


@when("the user opens the guide under Marks")
def user_opens_the_guide(context):
    context.speak.open_guide()
    assert context.speak.guide_is_shown(), "the guide under Marks is not on the screen"


def _word_stress_section_draws(context, expected):
    lines = context.speak.word_stress_lines()
    drawn = [line.drawn.text if line.drawn else None for line in lines]
    assert drawn == expected, (
        f"the guide's Word stress section does not draw its lines: it draws {drawn}, not {expected}"
    )
    cut = [line.written for line in lines if not line.drawn.readable]
    assert not cut, f"the guide's Word stress section cuts these lines short on the screen: {cut}"


@then('its Word stress section names "{mark}", a capital vowel, the acute accent and "{keys}"')
def word_stress_section_names(context, mark, keys):
    line = guide_shortcut_line(keys)
    # The first line names the mark, the capital vowel and the acute accent; the shortcut's line follows the old two.
    _word_stress_section_draws(context, [*word_stress_section(mark), line])
    named = context.speak.guide_shortcut_mentions(keys)
    assert named == [line], f"the guide names the shortcut in more than its one line: {named}"


@then('its Word stress section does not name "{keys}"')
def word_stress_section_does_not_name(context, keys):
    named = context.speak.guide_shortcut_mentions(keys)
    assert not named, f"the guide names a stress shortcut: {named}"
    # With the section not drawn, the absence of a shortcut would say nothing about the app.
    _word_stress_section_draws(context, word_stress_section("+"))


@when("the user points at the stress button")
def user_points_at_the_stress_button(context):
    context.speak.point_at_stress_button()


@then('its tooltip names "{keys}"')
def tooltip_names(context, keys):
    tooltip = context.speak.tooltip()
    assert tooltip is not None, "no tooltip is on show"
    own = context.speak.stress_button().help
    assert tooltip == own, f'the tooltip on show, "{tooltip}", is not the stress button\'s, "{own}"'
    named = stress_button_naming(keys)
    assert tooltip == named, f'the stress button\'s tooltip "{tooltip}" does not name "{keys}" as "{named}" does'


@when("a screen reader reads the text box head")
def screen_reader_reads_the_text_box_head(context):
    context.heard = context.speak.read_head_aloud()


@then("it names the stress button")
def screen_reader_names_the_stress_button(context):
    button = context.speak.stress_button_in(context.heard)
    heard = [spoken.name for spoken in context.heard]
    assert button is not None, f"a screen reader finds no stress button in the text box head, only {heard}"
    assert button.role == "button", f"a screen reader takes the stress button for a {button.role}"
    assert (button.name or "").startswith(STRESS_NAME), f"a screen reader calls the stress button {button.name!r}"


@when("the user presses the stress button")
def user_presses_the_stress_button(context):
    context.speak.press_stress_button()


@when("the user presses the stress shortcut")
def user_presses_the_stress_shortcut(context):
    context.speak.press_stress_shortcut()


@when('the user presses Ctrl with the key that types "\'" on that layout')
def user_presses_ctrl_with_the_apostrophe_key(context):
    context.speak.press_ctrl_with_apostrophe_key()


def _changes_the_text(context, press, name):
    # A press with nothing to take back or bring again would leave a later check of the text or caret passing.
    before = context.speak.stored_text()
    press()
    assert context.speak.stored_text() != before, f'{name} left the text "{before}" as it was'


@when("the user undoes once")
def user_undoes_once(context):
    _changes_the_text(context, context.speak.undo, "Undo")


@when("the user redoes once")
def user_redoes_once(context):
    _changes_the_text(context, context.speak.redo, "Redo")


@when("the user reaches the stress button with Tab and presses Space")
def user_presses_the_stress_button_from_the_keyboard(context):
    context.speak.tab_to_stress_button()
    # With the focus still in the text box, a later focus check would pass whatever the press does.
    assert not context.speak.text_box_has_focus(), "Tab left the keyboard focus in the text box"
    context.speak.press_space()


@then("the text box has the keyboard focus")
def text_box_has_the_keyboard_focus(context):
    assert context.speak.text_box_has_focus(), f"the keyboard focus is on {context.speak.focus()}, not the text box"


def _ends_up_on(context, start, end):
    """The app has these bytes selected, or its caret there, whichever end of a selection the caret is at."""
    held = tuple(sorted(context.speak.selection()))
    assert held == (start, end), f"the app has bytes {held[0]}..{held[1]} selected, not {start}..{end}"


@then('the selection is the {letter} of "{word}"')
def selection_is(context, letter, word):
    span = context.speak.find_letters(letter, word)
    _ends_up_on(context, span.start, span.end)


@then('the caret ends up just before the {letter} of "{word}"')
def caret_ends_up_just_before(context, letter, word):
    at = context.speak.find_letters(letter, word).start
    _ends_up_on(context, at, at)


@then('the caret ends up just after the {letter} of "{word}"')
def caret_ends_up_just_after(context, letter, word):
    at = context.speak.find_letters(letter, word).end
    _ends_up_on(context, at, at)


@when("the user selects all the text and copies it")
def user_copies_all_the_text(context):
    context.speak.copy_all()
    _ends_up_on(context, 0, context.speak.end_of_text())


@then('the clipboard holds "{text}"')
def clipboard_holds(context, text):
    held = context.speak.clipboard()
    assert held is not None, "the clipboard is empty"
    assert held == text, f'the clipboard holds "{held}", not "{text}"'


@when("the user generates speech")
def user_generates_speech(context):
    before = len(context.speak.asked_to_speak())
    context.speak.generate()
    assert len(context.speak.asked_to_speak()) > before, "Generate asked the engine to speak nothing"


@then('the engine is asked to speak "{text}"')
def engine_is_asked_to_speak(context, text):
    asked = context.speak.asked_to_speak()
    assert asked == [text], f"the engine was asked to speak {asked}, not {[text]}"


@then('speak-text.txt holds "{text}"')
def speak_text_file_holds(context, text):
    saved = context.speak.saved_text()
    assert saved is not None, "there is no speak-text.txt"
    assert saved == text, f'speak-text.txt holds "{saved}", not "{text}"'


@then('the text box shows "{text}"')
def text_box_shows(context, text):
    shown = context.speak.shown_text()
    assert shown is not None, "the screen has no text box"
    assert shown == text, f'the text box shows "{shown}", not "{text}"'
    assert context.speak.shown_text_is_readable(), f'the text box shows only a part of "{text}"'


@then('the stored text is "{text}"')
def stored_text_is(context, text):
    stored = context.speak.stored_text()
    assert stored == text, f'the stored text is "{stored}", not "{text}"'
