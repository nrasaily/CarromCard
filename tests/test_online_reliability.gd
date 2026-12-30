extends SceneTree
const OnlinePanel = preload("res://scripts/ui/online_panel.gd")
const Client = preload("res://scripts/network/api_client.gd")
var failures: int = 0
func check(value: bool, title: String) -> void:
    print("PASS: " if value else "FAIL: ",title)
    if not value: failures+=1

class FakeClient extends "res://scripts/network/api_client.gd":
    var responses: Array = []
    var drop_session: bool = false
    func raw(_host: Node,_endpoint: String,_method: int,_data: Dictionary,_authenticated: bool) -> Dictionary:
        if drop_session:
            logout()
        return responses.pop_front()

func state(revision: int=0) -> Dictionary:
    return {"ids":[1,2],"ready":[1,2],"turn":0,"revision":revision,"coins":[{"n":1,"x":300,"y":300}],"winner":null,"last":[],"hand":[[1,"S"]],"you":1,"players":[],"turn_deadline":null,"server_time":1000.0,"rematch_votes":[],"rematch_room_id":null}

func _initialize() -> void:
    call_deferred("run")

func run() -> void:
    check(Client.valid_base("https://game.example/api/"),"HTTPS deploy URL accepted")
    check(Client.valid_base("http://127.0.0.1:8000/api/"),"Loopback dev URL accepted")
    check(not Client.valid_base("http://game.example/api/") and not Client.valid_base("https://evil.example@game.example/api/"),"Unsafe remote URL rejected")
    var client = FakeClient.new()
    client.access="old";client.refresh_token="renew"
    client.responses=[{"code":401,"data":{}},{"code":0,"data":{}}]
    var result: Dictionary=await client.request(root,"sample/")
    check(result.code==0 and client.access=="old" and client.refresh_token=="renew","Transient refresh errors keep session")
    client.responses=[{"code":401,"data":{}},{"code":200,"data":{"access":"new"}},{"code":200,"data":{"ok":true}}]
    result=await client.request(root,"sample/")
    check(result.code==200 and client.access=="new" and not client.busy,"Token refresh retries request")
    client.responses=[{"code":200,"data":{"private":"old"}}]
    client.drop_session=true
    result=await client.request(root,"sample/")
    check(result.code==0 and client.access.is_empty() and not result.data.has("private"),"Stale response discarded after logout")

    var panel=OnlinePanel.new()
    root.add_child(panel)
    panel.set_process(false)
    panel.api.access="test"
    panel.active_room=1
    panel.board_room.text="1"
    panel.apply_board_result({"code":200,"data":state()})
    check(panel.can_shoot(),"Only synchronized current player can shoot")
    panel.apply_board_result({"code":0,"data":{}})
    check(not panel.can_shoot() and panel.active_room==1 and panel.retry_delay==4.0,"Network interruption blocks shooting and keeps room for reconnect")
    panel.apply_board_result({"code":503,"data":{}})
    check(panel.retry_delay==8.0,"Backoff increases")
    var next=state(1)
    next.turn=1
    next.replay={"revision":1,"frames":[[{"n":1,"x":300,"y":300}],[{"n":1,"x":320,"y":320}]]}
    panel.apply_board_result({"code":200,"data":next})
    check(panel.board_connected and panel.retry_delay==2.0 and panel.online_board.is_replaying(),"Reconnected board applies authorized replay")
    panel.apply_board_result({"code":200,"data":state()})
    check(panel.online_board.state.revision==1,"Older revision never rolls back board")
    panel.online_board._process(3.0)
    check(not panel.online_board.is_replaying() and not panel.can_shoot(),"Replay ends at canonical board; opponent turn disabled")
    var won=state(2)
    won.winner=1
    won.rematch_votes=[1]
    panel.apply_board_result({"code":200,"data":won})
    check(panel.vote_button.disabled and not panel.withdraw_button.disabled,"Voted player can withdraw rematch vote")
    won.rematch_room_id=7
    panel.apply_board_result({"code":200,"data":won})
    check(not panel.open_rematch_button.disabled and panel.withdraw_button.disabled,"Unanimous rematch opens distinct room")
    panel.logout_player()
    check(panel.active_room==0 and panel.online_board.state.is_empty() and panel.shoot_button.disabled,"Logout clears match and disables actions")
    panel.queue_free()
    await process_frame
    quit(1 if failures else 0)
