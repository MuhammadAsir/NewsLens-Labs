# ============================================================
# PASTE THIS AS A NEW CELL AT THE END OF THE NOTEBOOK (Section 29)
# Run it AFTER the fresh-data evaluation cell. It needs the notebook's
# variables: train_df, val_df, test_df, clean_df, original_counts,
# training_word_counts, test_true, test_predicted, conf_matrix,
# wrong_predictions, SAVE_DIR, CATEGORIES, LABEL_NAMES, predict_category.
# ============================================================
import shutil
from collections import Counter
from sklearn.metrics import classification_report

OUT = "ml_artifacts"
for sub in ["model", "metrics", "data_story", "fresh"]:
    os.makedirs(f"{OUT}/{sub}", exist_ok=True)

# --- Model files ---
for f in ["bangla_news_lstm_state_dict.pt", "vocab.json", "model_config.json"]:
    shutil.copy(f"{SAVE_DIR}/{f}", f"{OUT}/model/{f}")
shutil.copy(f"{SAVE_DIR}/test_metrics.json", f"{OUT}/metrics/test_metrics.json")

# --- Data story: split sizes (before/after cleaning) ---
pd.DataFrame([
    {"split": s, "original_rows": original_counts[s], "cleaned_rows": len(df)}
    for s, df in [("train", train_df), ("validation", val_df), ("test", test_df)]
]).to_csv(f"{OUT}/data_story/split_counts.csv", index=False)

# --- Data story: category counts per split ---
(clean_df.groupby(["split", "category"]).size()
         .reset_index(name="count")
         .to_csv(f"{OUT}/data_story/category_counts.csv", index=False))

# --- Data story: article lengths (no article text) ---
clean_df[["split", "category", "word_count", "character_count"]].to_csv(
    f"{OUT}/data_story/article_lengths.csv", index=False)

# --- Data story: top words overall and by category (training split) ---
pd.DataFrame(training_word_counts.most_common(30), columns=["word", "count"]).to_csv(
    f"{OUT}/data_story/top_words_overall.csv", index=False, encoding="utf-8-sig")

rows = []
for cat in CATEGORIES:
    c = Counter()
    for t in train_df.loc[train_df["category"] == cat, "text"]:
        c.update(tokenize(t))
    rows += [{"category": cat, "word": w, "count": n} for w, n in c.most_common(20)]
pd.DataFrame(rows).to_csv(f"{OUT}/data_story/top_words_by_category.csv",
                          index=False, encoding="utf-8-sig")

# --- Performance: classification report + confusion matrix ---
report = classification_report(test_true, test_predicted,
                               labels=list(range(len(CATEGORIES))),
                               target_names=CATEGORIES, output_dict=True, zero_division=0)
with open(f"{OUT}/metrics/classification_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2)

pd.DataFrame(conf_matrix, index=CATEGORIES, columns=CATEGORIES).to_csv(
    f"{OUT}/metrics/confusion_matrix.csv", encoding="utf-8-sig")

# --- Performance: example errors with confidence ---
err = wrong_predictions.sample(n=min(40, len(wrong_predictions)), random_state=42).copy()
err["confidence"] = err["text"].map(lambda t: predict_category(t)["confidence"])
err["text_preview"] = err["text"].str[:300].str.replace("\n", " ")
err[["true_category", "predicted_category", "confidence", "text_preview"]].to_csv(
    f"{OUT}/metrics/error_examples.csv", index=False, encoding="utf-8-sig")

# --- Fresh-data results (only if the fresh evaluation passed validation) ---
if "fresh_predicted" in globals():
    fp = fresh_df.copy()
    fp["predicted_label"] = [LABEL_NAMES[i] for i in fresh_predicted]
    fp["confidence"] = fp["text"].map(lambda t: predict_category(t)["confidence"])
    fp["correct"] = fp["true_label"] == fp["predicted_label"]
    fp.drop(columns=["text"]).to_csv(f"{OUT}/fresh/fresh_predictions.csv",
                                     index=False, encoding="utf-8-sig")
    shutil.copy("fresh/fresh_samples.csv", f"{OUT}/fresh/fresh_samples.csv")
    with open(f"{OUT}/metrics/fresh_metrics.json", "w") as f:
        json.dump({"fresh_accuracy": fresh_accuracy, "fresh_macro_f1": fresh_macro_f1,
                   "n_articles": len(fp)}, f, indent=2)
else:
    print("Fresh data not evaluated yet - fresh files skipped.")

# --- Zip for sending ---
shutil.make_archive("ml_artifacts", "zip", OUT)
print("Created ml_artifacts.zip. Contents:")
for root, _, files in os.walk(OUT):
    for name in sorted(files):
        print("-", os.path.join(root, name))
