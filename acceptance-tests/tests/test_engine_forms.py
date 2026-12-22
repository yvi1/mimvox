import pytest

from support.engine_forms import prepare_for_each_model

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
