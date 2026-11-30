from app.services.chat_postprocess import collapse_repetition


def test_collapse_repetition_removes_five_times_repeated_paragraph():
    para = (
        "Saya siap membantu analisis naskah, namun Anda belum menyertakan teks dokumen untuk dicek. "
        "Silakan kirimkan potongan naskah atau isi lengkap yang ingin Anda ulas."
    )
    repeated = "".join([para] * 5)
    cleaned = collapse_repetition(repeated)
    assert cleaned == para


def test_collapse_repetition_preserves_distinct_sentences():
    text = "Kalimat pertama yang cukup panjang untuk diuji. Kalimat kedua yang berbeda sepenuhnya."
    assert collapse_repetition(text) == text


def test_collapse_repetition_handles_citation_tags():
    text = (
        "Item terstruktur [S1] hingga [S8] adalah referensi dalam naskah. "
        "Untuk mengetahui nama penulis, silakan periksa halaman awal naskah lengkap.[S1] "
        "Item terstruktur [S1] hingga [S8] adalah referensi dalam naskah. "
        "Untuk mengetahui nama penulis, silakan periksa halaman awal naskah lengkap.[S8] "
        "Item terstruktur [S1] hingga [S8] adalah referensi dalam naskah."
    )
    cleaned = collapse_repetition(text)
    assert cleaned.count("Item terstruktur") == 1
    assert cleaned.count("Untuk mengetahui nama penulis") == 1
