"""Bangla NewsLens: load the trained models and classify one article.

Put this file in a Django app and the `model/` folder from ml_artifacts.zip
somewhere on the server, then:

    from newslens_predict import NewsLensPredictor, InvalidArticle
    predictor = NewsLensPredictor("ml_artifacts/model")     # create ONCE, not per request
    result = predictor.predict(text)                        # LSTM
    result = predictor.predict(text, model="lr")            # Logistic Regression

`predict` raises InvalidArticle (message is safe to show to the user) when the
text is empty or has no Bangla words.
"""
import json
import re
import unicodedata
from pathlib import Path

BANGLA_WORD_PATTERN = re.compile(r"[ঀ-৿‌‍]+")
SHORT_TEXT_WORDS = 50        # below this, warn: the models were trained on full articles
LOW_CONFIDENCE = 0.60        # below this, warn: the model is unsure


class InvalidArticle(ValueError):
    """The text cannot be classified."""


class NewsLensPredictor:
    def __init__(self, model_dir):
        self.model_dir = Path(model_dir)
        self.config = json.loads((self.model_dir / "model_config.json").read_text(encoding="utf-8"))
        names = self.config["label_names"]
        self.categories = [names[str(i)] for i in range(len(names))]
        self._lstm = None
        self._lr = None

    # --- text ---------------------------------------------------------------
    def _normalize(self, text):
        # Must match the notebook. Artifacts made before the Unicode fix have no
        # "unicode_normalization" setting, so their text is left unchanged.
        form = self.config.get("unicode_normalization")
        return unicodedata.normalize(form, text) if form else text

    def tokenize(self, text):
        return BANGLA_WORD_PATTERN.findall(self._normalize(str(text)))

    # --- models (each is loaded the first time it is used) --------------------
    def _load_lstm(self):
        import torch
        from torch import nn
        from torch.nn.utils.rnn import pack_padded_sequence, pad_packed_sequence

        cfg = self.config
        if not cfg["improved"]:
            raise RuntimeError("This file supports the bidirectional (IMPROVED = True) LSTM only.")

        class NewsLSTM(nn.Module):
            def __init__(self):
                super().__init__()
                self.embedding = nn.Embedding(cfg["vocab_size"], cfg["embedding_size"], padding_idx=cfg["pad_id"])
                self.lstm = nn.LSTM(cfg["embedding_size"], cfg["hidden_size"], batch_first=True, bidirectional=True)
                self.output_layer = nn.Linear(cfg["hidden_size"] * 2, cfg["number_of_classes"])

            def forward(self, input_ids, lengths):
                packed = pack_padded_sequence(self.embedding(input_ids), lengths, batch_first=True, enforce_sorted=False)
                outputs, _ = pad_packed_sequence(self.lstm(packed)[0], batch_first=True)
                return self.output_layer(outputs.max(dim=1).values)     # one article, so no padding

        vocab = json.loads((self.model_dir / "vocab.json").read_text(encoding="utf-8"))
        model = NewsLSTM()
        model.load_state_dict(torch.load(
            self.model_dir / "bangla_news_lstm_state_dict.pt", map_location="cpu", weights_only=True))
        model.eval()
        return model, vocab

    def _lstm_probabilities(self, words):
        import torch
        if self._lstm is None:
            self._lstm = self._load_lstm()
        model, vocab = self._lstm
        ids = [vocab.get(word, self.config["unknown_id"]) for word in words[:self.config["max_len"]]]
        with torch.no_grad():
            scores = model(torch.tensor([ids]), torch.tensor([len(ids)]))
        return torch.softmax(scores, dim=1)[0].tolist()

    def _lr_probabilities(self, text):
        if self._lr is None:
            import joblib
            self._lr = joblib.load(self.model_dir / "lr_pipeline.joblib")
        return self._lr.predict_proba([self._normalize(text)])[0].tolist()

    # --- public ---------------------------------------------------------------
    def predict(self, text, model="lstm"):
        if not isinstance(text, str) or not text.strip():
            raise InvalidArticle("Please paste a Bangla news article.")
        words = self.tokenize(text)
        if not words:
            raise InvalidArticle("No Bangla words were found. Please paste a Bangla news article.")

        if model == "lstm":
            probabilities = self._lstm_probabilities(words)
        elif model == "lr":
            probabilities = self._lr_probabilities(text)
        else:
            raise ValueError("model must be 'lstm' or 'lr'")

        best = max(range(len(probabilities)), key=probabilities.__getitem__)
        warnings = []
        if len(words) < SHORT_TEXT_WORDS:
            warnings.append("This text is short. The model was trained on full articles, so the result may be less reliable.")
        if model == "lstm" and len(words) > self.config["max_len"]:
            warnings.append(f"Only the first {self.config['max_len']} of {len(words)} words were read.")
        if probabilities[best] < LOW_CONFIDENCE:
            warnings.append("The model is not confident about this prediction.")
        return {
            "category": self.categories[best],
            "confidence": round(probabilities[best], 4),
            "probabilities": {c: round(p, 4) for c, p in zip(self.categories, probabilities)},
            "word_count": len(words),
            "warnings": warnings,
        }
