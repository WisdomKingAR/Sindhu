"""The translation model: which commit, and the hash of every code file.

The model ships Python code that runs on this machine. It was read before first
use: it builds the network and the tokenizer from the files beside it, with no
network, subprocess or file writing (the tokenizer can save its vocabulary, which
we never call). Read the new code before changing the revision or a hash.

Only English to Indian languages is used. The other direction was tried on
questions and dropped (docs/15).
"""

REPO = "ai4bharat/indictrans2-en-indic-dist-200M"
REVISION = "2cfd0a20057756d756bf3e53528f492afc52f91a"
CODE_SHA256 = {
    "configuration_indictrans.py": (
        "d7e4ce84efacc18981228f5071b00dba6e3bf165f8ea7bcc8ecdada8942e1a52"
    ),
    "modeling_indictrans.py": (
        "99a90c287f959ad4ad30c2dcfbd0bb0675e8658d6d40c1db3a218615a08f706f"
    ),
    "tokenization_indictrans.py": (
        "35396cf65b9fdc21379f8bc12cd658eec32fbe5de87a25fa5f4df190c5ffc4e3"
    ),
}
# Everything the model needs besides its code. pytorch_model.bin is the same
# weights again.
FILES = (
    "config.json",
    "generation_config.json",
    "special_tokens_map.json",
    "tokenizer_config.json",
    "dict.SRC.json",
    "dict.TGT.json",
    "model.SRC",
    "model.TGT",
    "model.safetensors",
)
