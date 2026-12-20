"""Exercise retained legacy dependencies on every supported Python minor."""

from pathlib import Path

import pytest
from defusedxml.common import EntitiesForbidden

from ezqt_app.cli.commands._create_qm_files import extract_translations_from_ts
from ezqt_app.services.translation.string_collector import StringCollector
from ezqt_app.utils.qt_translation import write_ts_catalog


@pytest.mark.parametrize(
    "text,language",
    [
        (
            "This application lets you configure the interface and save your settings.",
            "en",
        ),
        (
            "Cette application vous permet de configurer l'interface et de sauvegarder vos paramètres.",
            "fr",
        ),
        (
            "Diese Anwendung ermöglicht es Ihnen, die Benutzeroberfläche zu konfigurieren und Ihre Einstellungen zu speichern.",
            "de",
        ),
        (
            "Esta aplicación permite configurar la interfaz y guardar los ajustes del usuario.",
            "es",
        ),
    ],
)
def test_retained_language_detector_is_functional_and_repeatable(
    tmp_path, text, language
):
    collector = StringCollector(user_dir=tmp_path)
    assert [collector._detect_language(text) for _ in range(3)] == [language] * 3


def test_xml_entities_are_rejected_without_overwriting_source(tmp_path: Path):
    catalog = tmp_path / "unsafe.ts"
    source = """<!DOCTYPE TS [<!ENTITY example "entity text">]>
<TS><context><name>EzQt_App</name><message><source>Hello</source>
<translation>&example;</translation></message></context></TS>"""
    catalog.write_text(source)
    with pytest.raises(EntitiesForbidden):
        extract_translations_from_ts(catalog)
    with pytest.raises(EntitiesForbidden):
        write_ts_catalog(catalog, "fr", {"Hello": "Bonjour"})
    assert catalog.read_text() == source
