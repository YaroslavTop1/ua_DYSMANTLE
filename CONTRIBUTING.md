# 🤝 Contributing

English and Ukrainian are welcome in issues and pull requests.

## Report a problem

Check the [existing issues](https://github.com/YaroslavTop1/ua_DYSMANTLE/issues) first. Include the mod version, Steam game version, install mode and steps to reproduce. For a text problem, include the Ukrainian line, the English line if available, and where each appears. For an audio problem, name the scene or broadcast and give the effects and voice-slider settings.

## Make a change

1. Work on a branch and keep each pull request focused on one change.
2. Preserve translation keys, placeholders and control tags. Add editorial changes to [interface-overrides.json](localization/text/interface-overrides.json) and update the generated Ukrainian files if the change affects the package.
3. Run the relevant commands in the [build guide](docs/build.md). Describe which checks ran in the game and which ran locally.
4. Leave credentials, game archives, saves, generated EXEs and caches outside Git. Only attach redacted logs to public issues.

See [SECURITY.md](SECURITY.md) for reports that contain a credential or other sensitive material.
