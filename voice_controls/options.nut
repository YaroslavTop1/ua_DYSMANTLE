local ua_voice_ready = false;
local ua_voice_gain = 1.0;

function UA_VoiceSliderEnter()
{
    local value = NX_CallExtension("DYSMANTLE_UA_GetVoiceGain", "");
    ua_voice_ready = value != null && typeof value == "string" && value.find("gain:") == 0;
    UI_SetVisible("UA_VolVoice", ua_voice_ready);
    if (ua_voice_ready)
    {
        ua_voice_gain = value.slice(5).tofloat();
        UI_SetProperty("UA_VolVoice", "slider.value", ua_voice_gain);
    }
}

function UA_VoiceSliderUpdate()
{
    if (!ua_voice_ready) return;
    local value = UI_GetProperty("UA_VolVoice", "slider.value");
    if (value == null) return;
    local next = value.tofloat();
    if (next != ua_voice_gain)
    {
        ua_voice_gain = next;
        NX_CallExtension("DYSMANTLE_UA_SetVoiceGain", next.tostring());
    }
}

function UA_VoiceSliderReset()
{
    if (ua_voice_ready)
        UI_SetProperty("UA_VolVoice", "slider.value", 1.0);
}
