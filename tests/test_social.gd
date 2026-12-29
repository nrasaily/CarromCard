extends SceneTree
const Social = preload("res://scripts/core/social_session.gd")
var failures: int = 0
func check(value: bool, title: String) -> void:
    print("PASS: " if value else "FAIL: ", title)
    if not value:
        failures += 1
func _initialize() -> void:
    var s = Social.new()
    check(s.send(0,-1,"Good luck"),"Group message")
    check(s.send(0,1,"Hello"),"Direct message")
    check(s.visible(2,0).is_empty(),"Direct message filtered")
    check(s.visible(1,0).size() == 1,"Recipient sees direct message")
    check(not s.send(0,1,"  "),"Empty message rejected")
    check(s.request(0,1),"Call request")
    check(not s.respond(0,true),"Caller cannot accept own request")
    check(s.respond(1,false) and s.call.is_empty(),"Decline")
    check(s.request(0,1) and s.respond(1,true),"Recipient accepts")
    check(s.end(1),"End call")
    s.toggle_block(1,0)
    check(not s.send(0,1,"hello") and not s.request(0,1),"Block messages and calls")
    check(s.visible(1,-1).is_empty(),"Blocked group sender hidden")
    quit(1 if failures else 0)
