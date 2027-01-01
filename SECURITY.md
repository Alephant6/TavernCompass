# 安全 · Security

能冒充更新、读到或写到不该碰的东西、从上传的记录里认出人，这类问题请**不要开公开的 issue**，用 [GitHub 的私下报告](https://github.com/lihan3238/TavernCompass/security/advisories/new)。只维护最新一版。

For anything that could forge an update, touch what the overlay must not, or tell who a player is from an uploaded record, please use [private reporting](https://github.com/lihan3238/TavernCompass/security/advisories/new), not a public issue. Only the newest version is maintained.

- 更新要有发布者的签名才会装：公钥是 `taverncompass/update.py` 的 `RELEASE_KEYS`。 Updates are installed only when signed by the key in `RELEASE_KEYS`.
- 上传的每个字段写在 [docs/protocol.md](docs/protocol.md)。 Every uploaded field is listed there.
