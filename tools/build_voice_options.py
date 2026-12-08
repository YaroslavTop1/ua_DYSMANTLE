"""Build the Windows 1.4.1.8 OptionsUnified overrides from the installed game."""

import re
from pathlib import Path

from read_nexus_pak import read_index


ROOT = Path(__file__).resolve().parents[1]


def stock_options(archive):
    paths = {"ui/optionsunified.xml", "ui/optionsunified.nut"}
    result = {}
    with archive.open("rb") as stream:
        for name, offset, size, _, flags in list(read_index(stream)):
            if name.lower() in paths:
                if flags:
                    raise ValueError(f"Unsupported Nexus encoding: {name}")
                stream.seek(offset)
                payload = stream.read(size)
                if len(payload) != size:
                    raise ValueError(f"Could not read all bytes: {name}")
                result[name.lower()] = payload
    if result.keys() != paths:
        raise ValueError("The game archive is missing the audio options screen")
    return result


def build_voice_options(game):
    originals = stock_options(game / "data-windows.pak")
    # Nexus XML accepts backslash-escaped quotes inside attributes. Preserve that syntax byte for byte.
    xml = originals["ui/optionsunified.xml"].decode("latin-1")
    reset = list(re.finditer(r'^\t\t<node\r?\n\t\t name="ResetDefaults_Audio"', xml, re.MULTILINE))
    if len(reset) != 1 or xml.count('name="VolMusic"') != 1:
        raise ValueError("Audio options layout differs from the supported build")
    controls = '''\t\t<node
\t\t name="UA_VolVoice" type="SLIDER" inherit="DefaultSlider" parent="Tab_Audio"
\t\t position.z="-0.0392157" align="VCENTER" visible="false" slider.value="1"
\t\t/>

\t\t<node
\t\t name="UA_VolVoiceTitle" type="TEXTBOX" inherit="SmallTextbox" parent="UA_VolVoice"
\t\t position.x="-0.0223214" position.y="0.000744207" active="true" align="RIGHT,VCENTER"
\t\t textbox.textbox_width="350" textbox.text="Гучність озвучки" textbox.text_align="RIGHT,VCENTER"
\t\t localize="false"
\t\t/>

'''
    at = reset[0].start()
    newline = "\r\n" if "\r\n" in xml else "\n"
    xml = xml[:at] + controls.replace("\n", newline) + xml[at:]
    xml = xml.replace('encoding="iso-8859-1"', 'encoding="UTF-8"', 1).encode("utf-8")

    script = originals["ui/optionsunified.nut"].decode("ascii").replace("\r\n", "\n")
    hooks = {
        "function OnEnter()\n{": "\n\tUA_VoiceSliderEnter();",
        "function OnClick(name)\n{": '\n\tif (name == "ResetDefaults_Audio") UA_VoiceSliderReset();',
        "function OnUpdate(tdelta)\n{": "\n\tUA_VoiceSliderUpdate();",
    }
    for entry, hook in hooks.items():
        if script.count(entry) != 1:
            raise ValueError(f"Unexpected OptionsUnified script: {entry.splitlines()[0]}")
        script = script.replace(entry, entry + hook)
    script += "\n" + (ROOT / "voice_controls/options.nut").read_text(encoding="utf-8")
    return {"ui/OptionsUnified.xml": xml, "ui/OptionsUnified.nut": script.encode("utf-8")}
