# Clean submission snapshot

The original development repository and complete history remain preserved locally. This separate clean repository is the final technical submission snapshot extracted from the verified evidence archive; it contains no original development Git objects. Provenance is retained through source patches, original simulator commit identifiers, executable fingerprints and evidence manifests. Large raw traces, simulator binaries/builds, checkpoints and disk images remain outside this snapshot. The historical oversized-object blocker applies to the original repository, not this fresh repository. Nothing has been pushed.

This snapshot uses a new initial commit and does not contain the development history. Author identity is configured locally only. No remote is configured and no push is authorized.

FILE_INVENTORY.json is the immutable original archive inventory, verified before editing. CLEAN_RELEASE_INVENTORY.json separately records current release hashes, publication-only edits and exclusions. It does not claim modified files retain their original archive hashes.

The archive omitted standalone third-party license notices. The bundled portable Patricia test source is excluded pending license verification; its provenance and measured results remain. Canonical helper scripts are retained under scripts/run/. No simulator binary, raw trace, checkpoint, image or questionable third-party source is redistributed.
