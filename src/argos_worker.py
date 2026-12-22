"""Isolated CPU inference with the EN→FR OPUS-MT model packaged by Argos."""

import contextlib, json, re, sys, traceback


class Translator:
    def __init__(self):
        if sys.platform == "win32":
            import ctypes
            from pathlib import Path

            # Reuse the bundled Qt runtime on PCs without the system C++ runtime.
            try:
                self.cpp = ctypes.WinDLL("msvcp140.dll", winmode=0x800)
            except OSError:
                qt_bin = Path(sys.executable).parent / "packages/PyQt5/Qt5/bin"
                self.cpp = ctypes.WinDLL(str(qt_bin / "msvcp140.dll"))
        import ctranslate2, sentencepiece
        from install_argos import MODEL

        self.sp = sentencepiece.SentencePieceProcessor(
            model_proto=(MODEL / "sentencepiece.model").read_bytes()
        )
        self.model = ctranslate2.Translator(
            str(MODEL / "model"), device="cpu", inter_threads=1, intra_threads=2
        )

    def translate(self, text):
        lines = []
        for paragraph in text.split("\n"):
            parts = []
            for sentence in re.split(r'(?<=[.!?])\s+(?=[A-Z"“])', paragraph.strip()):
                tokens = self.sp.encode(sentence, out_type=str)
                while len(tokens) > 240:
                    end = next(
                        (i for i in range(240, 150, -1) if tokens[i].startswith("▁")),
                        240,
                    )
                    parts.append(tokens[:end])
                    tokens = tokens[end:]
                if tokens:
                    parts.append(tokens)
            if not parts:
                lines.append("")
                continue
            results = self.model.translate_batch(
                parts, beam_size=3, max_decoding_length=512, max_batch_size=16
            )
            values = [
                self.sp.decode(r.hypotheses[0])
                .replace("▁", " ")
                .replace("_", " ")
                .strip()
                for r in results
            ]
            if not all(values):
                raise RuntimeError("Traduction locale incomplète")
            lines.append(" ".join(" ".join(values).split()))
        return "\n".join(lines)


if __name__ == "__main__":
    protocol = sys.stdout
    translator = None
    for line in sys.stdin:
        try:
            with contextlib.redirect_stdout(sys.stderr):
                if translator is None:
                    translator = Translator()
                response = {"text": translator.translate(json.loads(line)["text"])}
        except Exception as exc:
            traceback.print_exc(file=sys.stderr)
            response = {"error": str(exc)}
        print(
            "STO_ARGOS:" + json.dumps(response, ensure_ascii=False),
            file=protocol,
            flush=True,
        )
