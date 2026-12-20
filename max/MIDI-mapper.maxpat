{
    "patcher": {
        "fileversion": 1,
        "appversion": {
            "major": 9,
            "minor": 2,
            "revision": 0,
            "architecture": "x64",
            "modernui": 1
        },
        "classnamespace": "box",
        "rect": [ 0.0, 0.0, 1000.0, 780.0 ],
        "boxes": [
            {
                "box": {
                    "id": "m-cc-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 20.0, 40.0, 20.0 ],
                    "text": "CC #"
                }
            },
            {
                "box": {
                    "id": "m-cc",
                    "maxclass": "number",
                    "maximum": 127,
                    "minimum": 0,
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "bang" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 60.0, 20.0, 50.0, 22.0 ]
                }
            },
            {
                "box": {
                    "id": "m-cc-init",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 130.0, 20.0, 85.0, 22.0 ],
                    "text": "loadmess 107"
                }
            },
            {
                "box": {
                    "id": "m-stream-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 55.0, 50.0, 20.0 ],
                    "text": "stream"
                }
            },
            {
                "box": {
                    "id": "m-stream",
                    "maxclass": "toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "int" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 70.0, 52.0, 24.0, 24.0 ]
                }
            },
            {
                "box": {
                    "id": "m-metro",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "bang" ],
                    "patching_rect": [ 70.0, 85.0, 60.0, 22.0 ],
                    "text": "metro 50"
                }
            },
            {
                "box": {
                    "id": "m-counter",
                    "maxclass": "newobj",
                    "numinlets": 5,
                    "numoutlets": 4,
                    "outlettype": [ "int", "", "", "int" ],
                    "patching_rect": [ 70.0, 115.0, 100.0, 22.0 ],
                    "text": "counter 2 0 127"
                }
            },
            {
                "box": {
                    "id": "m-slider",
                    "maxclass": "slider",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 20.0, 150.0, 220.0, 24.0 ]
                }
            },
            {
                "box": {
                    "id": "m-val",
                    "maxclass": "number",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "bang" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 250.0, 150.0, 50.0, 22.0 ]
                }
            },
            {
                "box": {
                    "id": "m-ctlout",
                    "maxclass": "newobj",
                    "numinlets": 3,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 195.0, 230.0, 22.0 ],
                    "text": "ctlout \"IAC Driver Euterpe\" 107 16"
                }
            },
            {
                "box": {
                    "id": "m-note",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 230.0, 330.0, 33.0 ],
                    "text": "Ch 16, IAC Driver Euterpe. Set CC #, stream on, Cmd-M in Live, click target, set Min/Max, next CC."
                }
            }
        ],
        "lines": [
            {
                "patchline": {
                    "destination": [ "m-ctlout", 1 ],
                    "source": [ "m-cc", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "m-cc", 0 ],
                    "source": [ "m-cc-init", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "m-slider", 0 ],
                    "source": [ "m-counter", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "m-counter", 0 ],
                    "source": [ "m-metro", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "m-ctlout", 0 ],
                    "order": 1,
                    "source": [ "m-slider", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "m-val", 0 ],
                    "order": 0,
                    "source": [ "m-slider", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "m-metro", 0 ],
                    "source": [ "m-stream", 0 ]
                }
            }
        ],
        "autosave": 0
    }
}