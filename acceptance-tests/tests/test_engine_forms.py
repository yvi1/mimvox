import pytest

from support.engine_forms import prepare_for_each_model, unequal_forms

# Echoes each call, so a form shows which backend name and language `normalize` got.
ECHO = """def normalize(text, lang, *, backend=None):
    return f"{backend}|{lang}|{text}"
"""


def fake_engine(folder, *names, normalize=ECHO):
    package = folder / "mimvox_engine"
    backends = package / "backends"
    backends.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (backends / "__init__.py").write_text(
        "from types import SimpleNamespace\n\n\n"
        "def all_backends():\n"
        f"    return [SimpleNamespace(name=name) for name in {list(names)!r}]\n",
        encoding="utf-8",
    )
    (backends / "omnivoice_text.py").write_text(normalize, encoding="utf-8")
    return folder


def test_each_model_gets_what_the_engine_makes_for_it():
    capital, acute = "мУка", "му́ка"
    prepared = prepare_for_each_model(["м+ука", "му́ка"], "ru")
    for name in ("chatterbox", "holos", "zonos"):
        assert prepared[name] == [acute, acute]
    for name in (None, "omnivoice"):
        assert prepared[name] == [capital, capital]


def test_normalize_is_called_for_every_backend_the_engine_lists(tmp_path):
    prepared = prepare_for_each_model(["м+ука", "му́ка"], "uk", fake_engine(tmp_path, "holos", "a_new_model"))
    assert prepared == {name: [f"{name}|uk|м+ука", f"{name}|uk|му́ка"] for name in (None, "holos", "a_new_model")}


def test_models_that_get_one_text_for_both_forms_pass():
    assert not unequal_forms({None: ["мУка", "мУка"], "holos": ["му́ка", "му́ка"]})


def test_every_model_that_gets_different_texts_is_named(tmp_path):
    differing = """def normalize(text, lang, *, backend=None):
    return "same" if backend == "holos" else text
"""
    engine = fake_engine(tmp_path, "holos", "a_new_model", normalize=differing)
    assert unequal_forms(prepare_for_each_model(["м+ука", "му́ка"], "ru", engine)) == [
        "backend None gets 'м+ука' for the plus and 'му́ка' for the acute",
        "backend 'a_new_model' gets 'м+ука' for the plus and 'му́ка' for the acute",
    ]


def test_a_model_that_gets_nothing_fails_even_when_both_forms_agree():
    assert unequal_forms({"holos": ["му́ка", "му́ка"], "zonos": ["", ""]}) == [
        "backend 'zonos' gets '' for the plus and '' for the acute"
    ]


def test_no_prepared_model_fails():
    assert unequal_forms({}) == ["no speech model's text was prepared"]


def test_an_engine_that_cannot_be_imported_fails(tmp_path):
    with pytest.raises(AssertionError, match="No module named 'mimvox_engine'"):
        prepare_for_each_model(["м+ука"], "ru", tmp_path)


def test_a_model_whose_text_cannot_be_prepared_fails(tmp_path):
    broken = "def normalize(text, lang, *, backend=None):\n    if backend:\n        raise ValueError(backend)\n"
    with pytest.raises(AssertionError, match="ValueError: a_new_model"):
        prepare_for_each_model(["м+ука"], "ru", fake_engine(tmp_path, "a_new_model", normalize=broken))


def test_an_engine_with_no_backends_fails(tmp_path):
    with pytest.raises(AssertionError, match="names no speech model"):
        prepare_for_each_model(["м+ука"], "ru", fake_engine(tmp_path))
