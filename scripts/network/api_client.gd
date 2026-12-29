extends RefCounted
var base: String = "http://127.0.0.1:8000/api/"
var access: String = ""
var refresh_token: String = ""
var busy: bool = false
func raw(host: Node, endpoint: String, method: int, data: Dictionary, authenticated: bool) -> Dictionary:
    var req = HTTPRequest.new()
    host.add_child(req)
    req.timeout = 12.0
    var headers = PackedStringArray(["Content-Type: application/json"])
    if authenticated and not access.is_empty():
        headers.append("Authorization: Bearer " + access)
    var body = "" if method == HTTPClient.METHOD_GET else JSON.stringify(data)
    var err = req.request(base + endpoint, headers, method, body)
    if err != OK:
        req.queue_free()
        return {"code":0,"data":{"detail":"Could not start request"}}
    var result: Array = await req.request_completed
    req.queue_free()
    if int(result[0]) != HTTPRequest.RESULT_SUCCESS:
        return {"code":0,"data":{"detail":"Server unreachable or network error"}}
    return {"code":int(result[1]),"data":JSON.parse_string(result[3].get_string_from_utf8())}
func request(host: Node, endpoint: String, method: int = HTTPClient.METHOD_GET, data: Dictionary = {}, authenticated: bool = true) -> Dictionary:
    if busy:
        return {"code":0,"data":{"detail":"Another request is running"}}
    busy = true
    var result: Dictionary = await raw(host,endpoint,method,data,authenticated)
    if authenticated and result.code == 401 and not refresh_token.is_empty():
        var renewal: Dictionary = await raw(host,"auth/refresh/",HTTPClient.METHOD_POST,{"refresh":refresh_token},false)
        if renewal.code == 200 and renewal.data is Dictionary and renewal.data.has("access"):
            access = str(renewal.data.access)
            refresh_token = str(renewal.data.get("refresh",refresh_token))
            result = await raw(host,endpoint,method,data,true)
        else:
            logout()
    busy = false
    return result
func logout() -> void:
    access = ""
    refresh_token = ""
