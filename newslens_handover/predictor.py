"""Bangla NewsLens - inference module for Django.

Copied from the notebook: same tokenizer, same NewsLSTM, same padding logic.
Create ONE Predictor at server start-up (e.g. module level or apps.py ready()),
not one per request.

    from predictor import Predictor
    predictor = Predictor("ml_artifacts/model")
    result = predictor.predict(article_text)
"""
import json
import re
from pathlib import Path

import torch
import torch.nn as nn
from torch.nn.utils.rnn import pack_padded_sequence, pad_packed_sequence

BANGLA_WORD_PATTERN = re.compile(r"[\u0980-\u09FF\u200c\u200d]+")


def tokenize(text):
    """Return Bangla-script word tokens (must match the notebook exactly)."""
    return BANGLA_WORD_PATTERN.findall(str(text))


class NewsLSTM(nn.Module):
    def __init__(self, vocabulary_size, embedding_size, hidden_size,
                 number_of_classes, pad_id=0, improved=True):
        super().__init__()
        self.pad_id = pad_id
        self.improved = improved
        self.embedding = nn.Embedding(vocabulary_size, embedding_size, padding_idx=pad_id)
        self.embed_dropout = nn.Dropout(0.2 if improved else 0.0)
        self.lstm = nn.LSTM(embedding_size, hidden_size, batch_first=True,
                            bidirectional=improved)
        self.dropout = nn.Dropout(0.4 if improved else 0.3)
        out_in = hidden_size * 2 if improved else hidden_size
        self.output_layer = nn.Linear(out_in, number_of_classes)

    def forward(self, input_ids, lengths):
        vectors = self.embed_dropout(self.embedding(input_ids))
        packed = pack_padded_sequence(vectors, lengths.cpu(), batch_first=True,
                                      enforce_sorted=False)
        packed_out, (last_hidden, _) = self.lstm(packed)
        if self.improved:
            out, _ = pad_packed_sequence(packed_out, batch_first=True,
                                         total_length=input_ids.size(1))
            pos = torch.arange(input_ids.size(1)).unsqueeze(0)
            real = pos < lengths.unsqueeze(1)
            out = out.masked_fill(~real.unsqueeze(-1), -1e9)
            final = out.max(dim=1).values
        else:
            final = last_hidden[-1]
        return self.output_layer(self.dropout(final))


class Predictor:
    LOW_CONFIDENCE = 0.60   # show a warning on the website below this
    MIN_WORDS = 50          # model was trained on full articles, not headlines

    def __init__(self, model_dir):
        model_dir = Path(model_dir)
        with open(model_dir / "model_config.json", encoding="utf-8") as f:
            self.cfg = json.load(f)
        with open(model_dir / "vocab.json", encoding="utf-8") as f:
            self.vocab = json.load(f)
        self.labels = {int(k): v for k, v in self.cfg["label_names"].items()}

        self.model = NewsLSTM(
            self.cfg["vocab_size"], self.cfg["embedding_size"],
            self.cfg["hidden_size"], self.cfg["number_of_classes"],
            self.cfg["pad_id"], self.cfg["improved"],
        )
        state = torch.load(model_dir / "bangla_news_lstm_state_dict.pt",
                           map_location="cpu")
        self.model.load_state_dict(state)
        self.model.eval()

    def predict(self, text):
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Please provide a non-empty Bangla news article.")

        words = tokenize(text)
        unk, pad = self.cfg["unknown_id"], self.cfg["pad_id"]
        max_len = self.cfg["max_len"]

        ids = [self.vocab.get(w, unk) for w in words[:max_len]] or [unk]
        n = len(ids)
        ids = ids + [pad] * (max_len - n)          # right-padding, as in training

        with torch.no_grad():
            scores = self.model(torch.tensor([ids], dtype=torch.long),
                                torch.tensor([n], dtype=torch.long))
            probs = torch.softmax(scores, dim=1)[0]

        top = int(probs.argmax())
        confidence = float(probs[top])

        warnings = []
        if not words:
            warnings.append("No Bangla words were found in the text.")
        elif len(words) < self.MIN_WORDS:
            warnings.append("Short input: the model was trained on full articles, "
                            "so headlines or short text may be less reliable.")
        if confidence < self.LOW_CONFIDENCE:
            warnings.append("Low confidence: please check this category manually.")

        return {
            "category": self.labels[top],
            "confidence": round(confidence, 4),
            "probabilities": {self.labels[i]: round(float(p), 4)
                              for i, p in enumerate(probs)},
            "bangla_word_count": len(words),
            "warnings": warnings,
        }
