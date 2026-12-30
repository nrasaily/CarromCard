extends RefCounted
const DEFAULT_BASE = "http://127.0.0.1:8000/api/"
var base: String = DEFAULT_BASE
var access: String = ""
var refresh_token: String = ""
var busy: bool = false
var generation: int = 0

func _init() -> void:
    var configured: String = str(ProjectSettings.get_setting("carrom/network/api_base",DEFAULT_BASE))
    if valid_base(configured):
        base = configured

static func valid_base(value: String) -> bool:
    # Never transmit credentials over a remote plain HTTP connection.
    var pattern = RegEx.new()
    pattern.compile("^https://[A-Za-z0-9.-]+(:[0-9]{1,5})?/api/$|^http://(127[.]0[.]0[.]1|localhost)(:[0-9]{1,5})?/api/$")
    return pattern.search(value) != null

func origin() -> String:
    return base.trim_suffix("/api/")

func raw(host: Node, endpoint: String, method: int, data: Dictionary, authenticated: bool) -> Dictionary:
    var req = HTTPRequest.new()
    host.add_child(req)
    req.timeout = 12.0
    req.max_redirects = 0
    req.body_size_limit = 4194304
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

func changed_session() -> Dictionary:
    busy = false
    return {"code":0,"data":{"detail":"Session changed"}}

func request(host: Node, endpoint: String, method: int = HTTPClient.METHOD_GET, data: Dictionary = {}, authenticated: bool = true) -> Dictionary:
    if busy:
        return {"code":0,"data":{"detail":"Another request is running"}}
    busy = true
    var request_generation: int = generation
    var result: Dictionary = await raw(host,endpoint,method,data,authenticated)
    if request_generation != generation:
        return changed_session()
    if authenticated and result.code == 401:
        if refresh_token.is_empty():
            logout()
        else:
            var renewal: Dictionary = await raw(host,"auth/refresh/",HTTPClient.METHOD_POST,{"refresh":refresh_token},false)
            if request_generation != generation:
                return changed_session()
            if renewal.code == 200 and renewal.data is Dictionary and renewal.data.has("access"):
                access = str(renewal.data.access)
                refresh_token = str(renewal.data.get("refresh",refresh_token))
                result = await raw(host,endpoint,method,data,true)
                if request_generation != generation:
                    return changed_session()
                if result.code == 401:
                    logout()
            elif renewal.code in [400,401,403]:
                logout()
                result = renewal
            else:
                # Network loss or server error is not evidence of revoked credentials.
                result = renewal
    busy = false
    return result

func logout() -> void:
    generation += 1
    access = ""
    refresh_token = ""
