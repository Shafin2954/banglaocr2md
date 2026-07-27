from banglaocr2md.pipeline import ConvertOptions, convert_pdf_to_markdown


def test_digital_pdf_headings_and_paragraph(digital_pdf):
    md = convert_pdf_to_markdown(digital_pdf)

    assert "# বাংলাদেশের ইতিহাস" in md
    assert "বাংলাদেশ দক্ষিণ এশিয়ার একটি দেশ।" in md
    assert "# জেলাভিত্তিক জনসংখ্যা" in md
    assert "# দ্বিতীয় পৃষ্ঠা" in md
    assert "এটি দ্বিতীয় পৃষ্ঠার একটি অনুচ্ছেদ।" in md


def test_digital_pdf_table_extracted_as_markdown(digital_pdf):
    md = convert_pdf_to_markdown(digital_pdf)

    assert "| জেলা | জনসংখ্যা | আয়তন |" in md
    assert "| --- | --- | --- |" in md
    assert "| ঢাকা | ২,২০,০০,০০০ | ১,৪৬৩ |" in md
    assert "| চট্টগ্রাম | ৭৭,০০,০০০ | ৫,২৮২ |" in md


def test_digital_pdf_reading_order(digital_pdf):
    md = convert_pdf_to_markdown(digital_pdf)

    heading_pos = md.index("বাংলাদেশের ইতিহাস")
    table_heading_pos = md.index("জেলাভিত্তিক জনসংখ্যা")
    table_pos = md.index("জেলা | জনসংখ্যা")
    page2_pos = md.index("দ্বিতীয় পৃষ্ঠা")

    assert heading_pos < table_heading_pos < table_pos < page2_pos


def test_page_separators_option(digital_pdf):
    md = convert_pdf_to_markdown(digital_pdf, ConvertOptions(page_separators=True))
    assert "<!-- page 1 -->" in md
    assert "<!-- page 2 -->" in md
