extends SceneTree
const LocaleMenu = preload("res://scripts/ui/localization.gd")
var failures: int = 0
func check(value: bool, title: String) -> void:
    print("PASS: " if value else "FAIL: ",title)
    if not value: failures+=1
func _initialize() -> void:
    for locale in LocaleMenu.LOCALES:
        LocaleMenu.apply(locale)
        var translated = TranslationServer.translate("PLAY FREE — PRACTICE")
        check((translated=="PLAY FREE — PRACTICE")== (locale=="en"),"Practice label: " + locale)
        var count_text: String = TranslationServer.translate("Skill, strategy and cards • %d players • %d bots")
        check(not (count_text % [4,1]).is_empty(),"Formatted player counts: " + locale)
        var tutorial: String = TranslationServer.translate("For 2–7 players, deal seven cards each. Eight players receive five each.")
        check(not tutorial.is_empty(),"Tutorial translation present: " + locale)
    LocaleMenu.apply("invalid")
    check(TranslationServer.get_locale()=="en","Unsupported locale falls back to English")
    quit(1 if failures else 0)
