// Get the CSRF token from the cookie
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}
const csrftoken = getCookie('csrftoken');

const size = 72
const quart = 72/4
const half = 72/2

var selectedType = 0;
var selectedTile = "";
const coordToPos = (ox, oy) => {
    x = ox * (size*.75)
    y = oy * size
    if (ox%2 == 1)
        y += size/2
    return [x, y]
}
const snapToEdge = (el, ox, oy) => {
    if (ox < quart) {
        if (oy < half) return ['nw', 0, 0]
        else return ['sw', 0, half]
    } else if (ox > quart && ox < (half+quart)) {
        if (oy < half) return ['n', quart, 0]
        else return ['s', quart, half] 
    } else {
        if (oy < half) return ['ne', (half+quart), 0]
        else return ['se', (half+quart), half] 
    }
}

var mapEl, regionEl, regionBoundsEl
var mapUrl = ""
const updateHex = async (id, type, tile, direction=null) => {
    console.log("updateHex")
    fetch("/cataphract/map/1", {
        method: "POST",
        headers: {"Content-Type": "application/json", "X-CSRFToken": csrftoken},
        body: JSON.stringify({"hex_id": id, "type": type, "tile": tile, "direction": direction }),
    })
    .then(response => {
        if (response.status == 200) {
            // console.log("done. need to refresh image")
            // mapEl.setAttribute("src", mapUrl + "?t=" + new Date().getTime())
        }
        return response.json()
    })
    .then(json => {
        console.log(">>>")
        console.log(json)
        mapEl.setAttribute("src", `/media/${json.data['new_src']}`)
        regionEl.setAttribute("src", `/media/${json.data['new_region_src']}`)
        regionBoundsEl.setAttribute("src", `/media/${json.data['new_region_bounds_src']}`)
        factionEl.setAttribute("src", `/media/${json.data['new_faction_src']}`)
        factionBoundsEl.setAttribute("src", `/media/${json.data['new_faction_bounds_src']}`)
    })
    .catch(error => console.error('Error:', error));
}

const pathCall = async (a, b) => {
    console.log("call for a path", a, b)
    fetch("/cataphract/map/path", {
        method: "POST",
        headers: {"Content-Type": "application/json", "X-CSRFToken": csrftoken},
        body: JSON.stringify({"a": a, "b": b}),
    })
    .then(response => {
        if (response.status == 200) {
            console.log("done. got path")
        }
        return response.json()
    })
    .then(json => {
        console.log(">>>")
        console.log(json)
        document.getElementById("path-overlay").src = "/media/temp_path.png?t=" + Date.now();
        
    })
    .catch(error => console.error('Error:', error));    
}


document.addEventListener("DOMContentLoaded", (_) => {
    mapEl = document.getElementById("map-image")
    regionEl = document.getElementById("region-overlay")
    regionBoundsEl = document.getElementById("region-bounds-overlay")
    factionEl = document.getElementById("faction-overlay")
    factionBoundsEl = document.getElementById("faction-bounds-overlay")
    mapUrl = mapEl.getAttribute("src")
    cursorAEl = document.getElementById("cursor-A")
    pathStartEl = null
    const allTiles = document.querySelectorAll(".tile")
    const cursorEl = document.getElementById("cursor")
    const edgeCursorEl = document.getElementById("edge-cursor")
    const starCursorEl = document.getElementById("star-cursor")
    var hoveringTile = null
    document.querySelectorAll("area").forEach( (el) => {
        el.addEventListener("mouseenter", (e) => {
            hoveringTile = el
            pos = coordToPos(el.dataset.x, el.dataset.y)
            cursorEl.style.left = `${pos[0]}px`
            cursorEl.style.top = `${pos[1]}px`
        })
        el.addEventListener("click", (e) => {
            e.preventDefault()
            console.log("clicky!", e.target.id, selectedType)
            if (selectedType == "road") {
                updateHex(e.target.id, selectedType, selectedTile, oldStarClass)
            } else if (selectedType == "river") {
                updateHex(e.target.id, selectedType, selectedTile, oldEdgeClass)
            } else if (selectedType == "path-tool") {
                console.log("path click")
                if (pathStartEl == null) {
                    pos = coordToPos(el.dataset.x, el.dataset.y)
                    cursorAEl.style.left = `${pos[0]}px`
                    cursorAEl.style.top = `${pos[1]}px`
                    cursorAEl.classList.remove('none')
                    pathStartEl = el
                } else {
                    pathCall(pathStartEl.id, el.id)
                    pathStartEl = null
                }
            } else {
                updateHex(e.target.id, selectedType, selectedTile)
            }
        })
    })
    const mapElOffset = mapEl.getClientRects()[0]
    var oldEdgeClass = "n";
    var oldStarClass = "n";
    document.getElementById("map").addEventListener("mousemove", (e) => {
        const el = document.elementFromPoint(e.clientX, e.clientY)
        const [hexX, hexY] = coordToPos(parseInt(el.dataset.x), parseInt(el.dataset.y))
        const xo = e.clientX - mapElOffset.x - hexX
        const yo = e.clientY - mapElOffset.y - hexY


        if (selectedType == "road") {
            const [edgeName, xOff, yOff] = snapToEdge(el, xo, yo);
            starCursorEl.style.left = `${hexX}px`
            starCursorEl.style.top = `${hexY}px`
            starCursorEl.classList.replace(oldStarClass, edgeName);
            oldStarClass = edgeName;
        }
        if (selectedType == "river") {
            const [edgeName, xOff, yOff] = snapToEdge(el, xo, yo);
            edgeCursorEl.style.left = `${hexX}px`
            edgeCursorEl.style.top = `${hexY}px`
            edgeCursorEl.classList.replace(oldEdgeClass, edgeName);
            oldEdgeClass = edgeName;
        }
    })
    document.querySelectorAll("img.tile").forEach( (el) => {
        el.addEventListener("click", (e) => {
            allTiles.forEach((el) => el.classList.remove("selected") )
            el.classList.add("selected")
            selectedType = el.dataset.type
            selectedTile = el.dataset.tile
            console.log("selected", selectedType)
        })
    })

    document.querySelectorAll(".layer-toggle").forEach((el) => {
        el.addEventListener("click", (e) => {
            document.getElementById(el.getAttribute("target")).classList.toggle("none");
        })
    })

    document.getElementById("path-tool").addEventListener("click", (e) => {
        console.log("path toolling")
        selectedType = "path-tool"

    })


})