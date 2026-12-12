# TODO

## Senior Dev audit

Findings from the review of `26e9526`. Track progress in the linked issues.

### Blocking

- [ ] Generate Qt-loadable translation files and fail on conversion errors · 01-QUAL-001 · [#21](https://github.com/neuraaak/ezqt-app/issues/21)

### Major

- [ ] Reject a second init call targeting a different project · 01-ARCH-001 · [#18](https://github.com/neuraaak/ezqt-app/issues/18)
- [ ] Build the window before setting bottom-bar metadata · 01-ARCH-002 · [#19](https://github.com/neuraaak/ezqt-app/issues/19)
- [ ] Generate assets in the active custom bin directory · 01-ARCH-003 · [#17](https://github.com/neuraaak/ezqt-app/issues/17)
- [ ] Extend CI to Python 3.15 and cover supported desktop platforms · 01-CONF-001 · [#29](https://github.com/neuraaak/ezqt-app/issues/29)
- [ ] Verify the version tag commit before publishing to PyPI · 01-CONF-002 · [#28](https://github.com/neuraaak/ezqt-app/issues/28)
- [ ] Verify redistribution terms for bundled Segoe UI fonts · 01-CONF-003 · [#30](https://github.com/neuraaak/ezqt-app/issues/30)
- [ ] Batch automatic translation persistence off the GUI thread · 01-PERF-001 · [#27](https://github.com/neuraaak/ezqt-app/issues/27)
- [ ] Bound the number of automatic translation workers · 01-PERF-002 · [#26](https://github.com/neuraaak/ezqt-app/issues/26)
- [ ] Return cached automatic translations on the synchronous path · 01-QUAL-002 · [#25](https://github.com/neuraaak/ezqt-app/issues/25)
- [ ] Count only dispatched automatic translation jobs as pending · 01-QUAL-003 · [#24](https://github.com/neuraaak/ezqt-app/issues/24)
- [ ] Keep completed automatic translations tied to their target language · 01-QUAL-004 · [#22](https://github.com/neuraaak/ezqt-app/issues/22)
- [ ] Validate the top-level YAML shape before caching configuration · 01-QUAL-005 · [#23](https://github.com/neuraaak/ezqt-app/issues/23)
- [ ] Isolate the user translation cache in integration tests · 01-QUAL-006 · [#20](https://github.com/neuraaak/ezqt-app/issues/20)

## Previously tracked

- [ ] Track the maintenance status of langdetect and defusedxml · [#11](https://github.com/neuraaak/ezqt-app/issues/11)
- [ ] Migrate the documentation site to Zensical · [#9](https://github.com/neuraaak/ezqt-app/issues/9)
