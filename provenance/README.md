# Record the inputs to an evaluation

If an evaluation depends on a prompt, a fixture dataset or a scoring script, record the exact files alongside its results. SEF can identify each input by its repository-relative path, committed revision and SHA-256 digest.

From a SEF Git checkout, try the check with the sample producer and its independent reader.

```sh
python3 tools/verify_origin.py . --record \
  templates/project/engineering/produce.py \
  templates/project/engineering/check_delivery.py > /tmp/sef-example-inputs.json
python3 tools/verify_origin.py . --manifest /tmp/sef-example-inputs.json
```

For your own evaluation, pass your project's Git directory as the first argument and select its input paths. Save the generated manifest with the evaluation evidence. A reviewer can verify those bytes from another checkout containing the recorded commit, even after the branch advances. A missing revision, missing file or mismatched digest makes verification fail.

The manifest covers committed files. Record model versions, remote datasets, environment details and observed evaluation outcomes separately. The optional Git check needs a repository with history. The quickstart and report example also work from an extracted release ZIP.
