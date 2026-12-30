from backend.sentence_display import sentence_display

def test_separates_imported_romaji_and_vietnamese_without_changing_source():
    original={'ja':'このスープは変な味がします。\nKono suupu wa hen na aji ga shimasu.\nMón súp này có vị lạ.','en':'','source':'smart-quiz-data,openjlpt'}
    result=sentence_display(original)
    assert result['ja']=='このスープは変な味がします。'
    assert result['vi']=='Món súp này có vị lạ.'
    assert 'Kono suupu' in original['ja'] and result['source']==original['source']

def test_preserves_technical_latin_in_japanese_and_real_english_translation():
    row={'ja':'USBメモリーを使います。','en':'I use a USB flash drive.','source':'example'}
    assert sentence_display(row)['ja']==row['ja']
    assert sentence_display(row)['en']==row['en']
    english={'ja':'学校へ行きます。\nI go to school.\nTôi đi học.','en':''}
    assert sentence_display(english)['ja']==english['ja']

def test_known_smart_quiz_triple_does_not_require_a_romaji_particle():
    row={'ja':'こちらへどうぞ。\nKochira e douzo.\nXin mời đi lối này.','en':'','source':'smart-quiz-data'}
    assert sentence_display(row)['ja']=='こちらへどうぞ。'
    assert sentence_display(row)['vi']=='Xin mời đi lối này.'
