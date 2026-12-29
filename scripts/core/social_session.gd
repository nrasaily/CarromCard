extends RefCounted
var messages: Array = []
var blocked: Dictionary = {}
var pending: Dictionary = {}
var call: Dictionary = {}
func key(a: int,b: int) -> String:
    return "%d:%d" % [a,b]
func allowed(a: int,b: int) -> bool:
    return a != b and not blocked.has(key(a,b)) and not blocked.has(key(b,a))
func send(a: int,b: int,body: String) -> bool:
    var clean = body.strip_edges()
    if clean.is_empty() or clean.length() > 240 or a < 0 or b < -1:
        return false
    if b != -1 and not allowed(a,b):
        return false
    messages.append({"from":a,"to":b,"text":clean})
    if messages.size() > 200:
        messages.pop_front()
    return true
func visible(a: int,b: int) -> Array:
    var result: Array = []
    for m in messages:
        if int(m["from"]) != a and (blocked.has(key(a,int(m["from"]))) or blocked.has(key(int(m["from"]),a))):
            continue
        if b == -1 and int(m["to"]) == -1:
            result.append(m)
        elif b != -1 and ((int(m["from"]) == a and int(m["to"]) == b) or (int(m["from"]) == b and int(m["to"]) == a)):
            result.append(m)
    return result
func request(a: int,b: int) -> bool:
    if not allowed(a,b) or not pending.is_empty() or not call.is_empty():
        return false
    pending = {"from":a,"to":b}
    return true
func respond(a: int,accept: bool) -> bool:
    if pending.is_empty() or int(pending["to"]) != a:
        return false
    if accept:
        call = pending.duplicate()
    pending.clear()
    return true
func end(a: int) -> bool:
    if not call.is_empty() and (int(call["from"]) == a or int(call["to"]) == a):
        call.clear()
        return true
    if not pending.is_empty() and int(pending["from"]) == a:
        pending.clear()
        return true
    return false
func toggle_block(a: int,b: int) -> void:
    if a == b or b < 0:
        return
    var k = key(a,b)
    if blocked.has(k):
        blocked.erase(k)
    else:
        blocked[k] = true
        if not pending.is_empty() and not allowed(int(pending["from"]),int(pending["to"])):
            pending.clear()
        if not call.is_empty() and not allowed(int(call["from"]),int(call["to"])):
            call.clear()
