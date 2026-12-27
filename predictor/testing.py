"""Helpers for tests: our own invented Bangla text (not copied from any news site)."""

TOPIC_WORDS = {
    "sports": "ক্রিকেট ম্যাচ মাঠ দল খেলোয়াড় জয় গোল টুর্নামেন্ট কোচ দর্শক ব্যাট বল রান উইকেট ফাইনাল".split(),
    "business": "বাজার ব্যাংক ব্যবসা টাকা শেয়ার দাম বিনিয়োগ রপ্তানি আমদানি কারখানা ঋণ মুনাফা অর্থনীতি".split(),
    "technology": "কম্পিউটার মোবাইল ইন্টারনেট সফটওয়্যার অ্যাপ প্রযুক্তি ডেটা নেটওয়ার্ক রোবট প্রসেসর".split(),
}
CONNECTORS = "আজ এই সেই ও এবং কিন্তু তাই খুব নতুন বড় ভালো".split()


def make_bangla_text(n_words, topic="sports"):
    """A string of exactly n_words Bangla words, built by cycling a small word list."""
    words = []
    pool = TOPIC_WORDS[topic]
    i = 0
    while len(words) < n_words:
        words.append(pool[i % len(pool)])
        if len(words) < n_words:
            words.append(CONNECTORS[i % len(CONNECTORS)])
        i += 1
    return " ".join(words)
