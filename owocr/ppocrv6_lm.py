"""Optional character n-gram language model for PP-OCRv6 Manga.

Adapted from Kellenok/PP-OCRv6_manga ctc_lm.py (Apache-2.0):
https://huggingface.co/Kellenok/PP-OCRv6_manga/blob/d658389/ctc_lm.py
"""
import difflib
import math
import unicodedata

import numpy as np


def _has_kana(text):
    return any("\u3041" <= char <= "\u3096" or "\u30a1" <= char <= "\u30fa" for char in text)


BOS, EOS = "\x02", "\x03"
PROTECTED = set("ー〜~♡♥❤…・.,!?！？、。「」『』()（）-―") | set(chr(c) for c in range(33, 127))
MARKS = set("♡♥❤♪♫☆★〜～")
SMALL_KANA = {
    **dict(zip("ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮ", "あいうえおつやゆよわアイウエオツヤユヨワ")),
    **dict(zip("あいうえおつやゆよわアイウエオツヤユヨワ", "ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮ")),
}


def _fold_char(char):
    char = unicodedata.normalize("NFKC", char)
    if len(char) != 1:
        return char
    if char in "ー―─—–‐-":
        return "ー"
    if char in "~〜～":
        return "〜"
    if char in "・…‥.":
        return "・"
    return char


def _fold_text(text):
    return "".join(
        _fold_char(char)
        for char in unicodedata.normalize("NFKC", text or "")
        if not char.isspace()
    )


class CtcLm:
    """CTC prefix-beam decoder with the model's compact character n-gram LM."""

    def __init__(
        self,
        vocabulary,
        lm_path,
        alpha=0.35,
        beta=2.0,
        beam=10,
        candidates=8,
        gate=1.01,
        lock=1.01,
        adapt=0.0,
        veto="1mrsk",
        runneutral=False,
    ):
        self.cache = {}
        self.vocab = vocabulary
        self.folded_vocab = [
            _fold_text(token) if index else ""
            for index, token in enumerate(vocabulary)
        ]
        self.alpha = alpha
        self.beta = beta
        self.beam_width = beam
        self.candidates = candidates
        self.gate = gate
        self.lock = math.log(lock) if lock <= 1 else 1.0
        self.adapt = adapt
        self.veto = veto
        self.runneutral = runneutral

        with np.load(lm_path, allow_pickle=False) as data:
            chars = list(data["chars"])
            self.N = int(data["N"])
            self.V = int(data["V"])
            def unpack_key(key):
                key = int(key)
                return "".join(
                    chars[((key >> (12 * index)) & 4095) - 1]
                    for index in range(key >> 60)
                )
            self.a = dict(zip(
                map(unpack_key, data["gk"]),
                np.exp(data["gv"].astype(np.float64)),
            ))
            self.b = dict(zip(
                map(unpack_key, data["ck"]),
                np.exp(data["cv"].astype(np.float64)),
            ))

    def _language_probability(self, history, token, nmax=None):
        key = (history, token, nmax)
        if key in self.cache:
            return self.cache[key]

        probability = 1.0 / self.V
        for n in range(1, (nmax or self.N) + 1):
            context = history[len(history) - n + 1:] if n > 1 else ""
            backoff = self.b.get(context)
            if backoff is None:
                continue
            probability = self.a.get(context + token, 0.0) + backoff * probability

        score = math.log(max(1e-12, probability))
        self.cache[key] = score
        return score

    def _score_sequence(self, history, text):
        score = 0.0
        for char in text:
            if self.runneutral and len(history) >= 2 and char == history[-1] == history[-2]:
                continue
            score += self._language_probability(history, char)
            history = (history + char)[-(self.N - 1):]
        return score, history

    def __call__(self, probabilities, greedy):
        if self.alpha <= 0 or not _has_kana(greedy):
            return greedy

        confidence = float(probabilities.max(-1).min())
        if self.gate <= 1 and confidence >= self.gate:
            return greedy

        top = np.argpartition(
            -probabilities,
            min(12, probabilities.shape[-1] - 1),
            axis=-1,
        )[:, :12]
        values = np.take_along_axis(probabilities, top, -1)
        top = np.take_along_axis(top, np.argsort(-values, -1), -1)
        log_probs = np.log(
            np.take_along_axis(probabilities, top, -1) + 1e-12
        )

        negative_infinity = -1e30
        beams = {(): [0.0, negative_infinity, 0.0, BOS * (self.N - 1)]}
        weight = min(1.0, (1 - confidence) / self.adapt) if self.adapt > 0 else 1.0
        alpha = self.alpha * weight
        beta = self.beta * weight

        for timestep in range(top.shape[0]):
            ids = top[timestep]
            scores = log_probs[timestep]
            candidates = [
                (int(index), float(score))
                for index, score in zip(ids[:self.candidates], scores[:self.candidates])
                if score > -9.0
            ]
            id_list = list(ids)
            blank_probability = float(scores[id_list.index(0)]) if 0 in id_list else -20.0
            next_beams = {}

            if scores[0] >= self.lock:
                candidates = candidates[:1]
                blank_probability = 0.0 if ids[0] == 0 else negative_infinity

            def add(prefix, blank_score, nonblank_score, lm_score, history):
                existing = next_beams.get(prefix)
                if existing is None:
                    next_beams[prefix] = [blank_score, nonblank_score, lm_score, history]
                else:
                    existing[0] = np.logaddexp(existing[0], blank_score)
                    existing[1] = np.logaddexp(existing[1], nonblank_score)

            for prefix, (blank_score, nonblank_score, lm_score, history) in beams.items():
                total_score = np.logaddexp(blank_score, nonblank_score)
                add(prefix, total_score + blank_probability, negative_infinity, lm_score, history)
                last_token = prefix[-1] if prefix else None

                for index, score in candidates:
                    if index == 0:
                        continue
                    if index == last_token:
                        add(prefix, negative_infinity, nonblank_score + score, lm_score, history)
                        if blank_score > negative_infinity / 2:
                            delta, next_history = self._score_sequence(
                                history, self.folded_vocab[index]
                            )
                            add(
                                prefix + (index,),
                                negative_infinity,
                                blank_score + score,
                                lm_score + delta,
                                next_history,
                            )
                    else:
                        delta, next_history = self._score_sequence(
                            history, self.folded_vocab[index]
                        )
                        add(
                            prefix + (index,),
                            negative_infinity,
                            total_score + score,
                            lm_score + delta,
                            next_history,
                        )

            beams = dict(sorted(
                next_beams.items(),
                key=lambda item: (
                    np.logaddexp(item[1][0], item[1][1])
                    + alpha * item[1][2]
                    + beta * len(item[0])
                ),
                reverse=True,
            )[:self.beam_width])

        best = max(
            beams.items(),
            key=lambda item: (
                np.logaddexp(item[1][0], item[1][1])
                + alpha * (
                    item[1][2]
                    + self._language_probability(item[1][3], EOS)
                )
                + beta * len(item[0])
            ),
        )
        predicted = "".join(self.vocab[index] for index in best[0])
        return self._apply_veto(greedy, predicted) if self.veto and predicted != greedy else predicted

    def _apply_veto(self, original, predicted):
        policy = self.veto if isinstance(self.veto, str) else "1mrsk"
        insertion_limit = 0
        if "i" in policy:
            suffix = policy[policy.index("i") + 1:]
            for marker in "mrsk":
                suffix = suffix.split(marker)[0]
            insertion_limit = int(suffix or 0)

        result = []
        for operation, i1, i2, j1, j2 in difflib.SequenceMatcher(
            None, original, predicted, autojunk=False
        ).get_opcodes():
            old = original[i1:i2]
            new = predicted[j1:j2]

            if operation == "equal":
                result.append(new)
            elif operation == "insert" and insertion_limit and len(new) >= insertion_limit:
                result.append("")
            elif "m" in policy and any(char in MARKS for char in old + new):
                result.append(old)
            elif "r" in policy and len(set(old + new)) == 1:
                result.append(old)
            elif "s" in policy and len(old) == len(new) and all(
                left == right or SMALL_KANA.get(left) == right
                for left, right in zip(old, new)
            ):
                result.append(old)
            elif "k" in policy and len(new) < len(old) and any(
                "\u4e00" <= char <= "\u9fff"
                or "\u3400" <= char <= "\u4dbf"
                or "\uf900" <= char <= "\ufaff"
                for char in old
            ):
                result.append(old)
            elif all(char in PROTECTED for char in old + new):
                result.append(old)
            else:
                result.append(new)

        return "".join(result)
