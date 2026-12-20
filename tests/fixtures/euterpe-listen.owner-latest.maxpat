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
        "rect": [ 80.0, 80.0, 1950.0, 1600.0 ],
        "boxes": [
            {
                "box": {
                    "id": "st-unpack",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 9,
                    "outlettype": [ "int", "float", "int", "int", "int", "int", "int", "int", "int" ],
                    "patching_rect": [ 1827.0, 173.0, 330.0, 22.0 ],
                    "text": "unpack i f i i i i i i i"
                }
            },
            {
                "box": {
                    "id": "st-region",
                    "ignoreclick": 1,
                    "maxclass": "live.tab",
                    "num_lines_patching": 2,
                    "num_lines_presentation": 3,
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "", "", "float" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1827.0, 223.0, 420.0, 24.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 246.0, 316.0, 443.0, 39.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_enum": [ "Kleros", "Mnemosyne", "Auguries", "Fearful Symmetry", "A Grain of Sand" ],
                            "parameter_longname": "eu-region",
                            "parameter_mmax": 4,
                            "parameter_modmode": 0,
                            "parameter_shortname": "region",
                            "parameter_type": 2,
                            "parameter_unitstyle": 9
                        }
                    },
                    "varname": "eu-region"
                }
            },
            {
                "box": {
                    "id": "st-index",
                    "ignoreclick": 1,
                    "maxclass": "live.slider",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "orientation": 1,
                    "outlettype": [ "", "float" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1827.0, 263.0, 200.0, 41.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 246.0, 358.0, 443.0, 41.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_longname": "eu-dissolution",
                            "parameter_mmax": 1.0,
                            "parameter_modmode": 0,
                            "parameter_shortname": "dissolution",
                            "parameter_type": 0,
                            "parameter_unitstyle": 1
                        }
                    },
                    "varname": "eu-dissolution"
                }
            },
            {
                "box": {
                    "id": "st-frozen",
                    "ignoreclick": 1,
                    "maxclass": "live.toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1887.0, 323.0, 24.0, 24.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 246.0, 407.0, 47.0, 39.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_enum": [ "off", "on" ],
                            "parameter_longname": "eu-led-frozen",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "frozen",
                            "parameter_type": 2
                        }
                    },
                    "varname": "eu-led-frozen"
                }
            },
            {
                "box": {
                    "id": "st-silenced",
                    "ignoreclick": 1,
                    "maxclass": "live.toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1927.0, 323.0, 24.0, 24.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 316.0, 407.0, 47.0, 39.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_enum": [ "off", "on" ],
                            "parameter_longname": "eu-led-silenced",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "silenced",
                            "parameter_type": 2
                        }
                    },
                    "varname": "eu-led-silenced"
                }
            },
            {
                "box": {
                    "id": "st-ending",
                    "ignoreclick": 1,
                    "maxclass": "live.toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1967.0, 323.0, 24.0, 24.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 386.0, 407.0, 47.0, 39.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_enum": [ "off", "on" ],
                            "parameter_longname": "eu-led-ending",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "ending",
                            "parameter_type": 2
                        }
                    },
                    "varname": "eu-led-ending"
                }
            },
            {
                "box": {
                    "id": "st-macrostale",
                    "ignoreclick": 1,
                    "maxclass": "live.toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 2007.0, 323.0, 24.0, 24.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 456.0, 407.0, 47.0, 39.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_enum": [ "off", "on" ],
                            "parameter_longname": "eu-led-macro-stale",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "LLM stale",
                            "parameter_type": 2
                        }
                    },
                    "varname": "eu-led-macro-stale"
                }
            },
            {
                "box": {
                    "id": "st-runaway",
                    "ignoreclick": 1,
                    "maxclass": "live.toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 2047.0, 323.0, 24.0, 24.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 526.0, 407.0, 47.0, 39.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_enum": [ "off", "on" ],
                            "parameter_longname": "eu-led-runaway",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "runaway",
                            "parameter_type": 2
                        }
                    },
                    "varname": "eu-led-runaway"
                }
            },
            {
                "box": {
                    "id": "st-selfecho",
                    "ignoreclick": 1,
                    "maxclass": "live.toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 2087.0, 323.0, 24.0, 24.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 596.0, 407.0, 47.0, 39.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_enum": [ "off", "on" ],
                            "parameter_longname": "eu-led-self-echo",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "self-echo",
                            "parameter_type": 2
                        }
                    },
                    "varname": "eu-led-self-echo"
                }
            },
            {
                "box": {
                    "id": "st-led-labels",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1887.0, 353.0, 360.0, 33.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 246.0, 451.0, 443.0, 20.0 ],
                    "text": "frozen           silenced         ending        LLM stale      runaway       self-echo"
                }
            },
            {
                "box": {
                    "id": "st-pc-none",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 2,
                    "outlettype": [ "bang", "" ],
                    "patching_rect": [ 2127.0, 223.0, 45.0, 22.0 ],
                    "text": "sel -1"
                }
            },
            {
                "box": {
                    "id": "st-pc-dash",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 2127.0, 253.0, 30.0, 22.0 ],
                    "text": "12"
                }
            },
            {
                "box": {
                    "id": "st-pitch",
                    "ignoreclick": 1,
                    "maxclass": "live.tab",
                    "num_lines_patching": 2,
                    "num_lines_presentation": 1,
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "", "", "float" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1904.0, 389.0, 300.0, 24.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 246.0, 471.0, 443.0, 39.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_enum": [ "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B", "–" ],
                            "parameter_longname": "eu-pitch",
                            "parameter_mmax": 12,
                            "parameter_modmode": 0,
                            "parameter_shortname": "pitch",
                            "parameter_type": 2,
                            "parameter_unitstyle": 9
                        }
                    },
                    "varname": "eu-pitch"
                }
            },
            {
                "box": {
                    "id": "obj-9",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1625.0, 65.0, 72.0, 22.0 ],
                    "text": "prepend set"
                }
            },
            {
                "box": {
                    "id": "obj-8",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1618.0, 98.0, 307.0, 20.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 247.0, 527.0, 307.0, 20.0 ],
                    "text": "/euterpe/features 12979 0 -39.21 460.00 0 -1.00 0.00"
                }
            },
            {
                "box": {
                    "id": "obj-5",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "", "", "int" ],
                    "patching_rect": [ 1630.0, 34.5, 50.0, 22.0 ],
                    "text": "console"
                }
            },
            {
                "box": {
                    "id": "title",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 10.0, 1380.0, 20.0 ],
                    "text": "EUTERPE LISTEN — local numeric analysis only; no audio output or recording"
                }
            },
            {
                "box": {
                    "id": "aggregate-channel-plan",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 40.0, 1420.0, 20.0 ],
                    "text": "Max input device: “Local aggregate device” aggregate, 48 kHz; aggregate inputs 1–12 = Model 12, 13–28 = BlackHole 1–16."
                }
            },
            {
                "box": {
                    "id": "mic-channel-plan",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 66.0, 1460.0, 20.0 ],
                    "text": "Lottery In: adc~ 1 2 = aggregate inputs 1/2, Model 12 Ext. In 1/2. Select ch 1, ch 2, or sum/2; default is phase-safe average (OWNER TO CONFIRM)."
                }
            },
            {
                "box": {
                    "id": "voice-channel-plan",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 92.0, 1460.0, 20.0 ],
                    "text": "Output tap (analysis only): Live Program Bus → Ext. Out 13/14 → BlackHole 3–4 = aggregate inputs 15–16; never a Live input (OWNER CHECK)"
                }
            },
            {
                "box": {
                    "id": "channel-reservations",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 118.0, 1480.0, 20.0 ],
                    "text": "BlackHole 1–2 are reserved for say→sox; do not analyze them. Leave owner Max uses on BlackHole ≥5 untouched. No route is live-verified."
                }
            },
            {
                "box": {
                    "activebgoncolor": [ 0.0, 0.8549019607843137, 0.2823529411764706, 1.0 ],
                    "id": "obj-12",
                    "maxclass": "live.toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 872.0, 37.0, 29.0, 26.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 152.5, 168.5, 49.0, 48.0 ],
                    "saved_attribute_attributes": {
                        "activebgoncolor": {
                            "expression": "themecolor.live_macro_assignment"
                        },
                        "valueof": {
                            "parameter_enum": [ "off", "on" ],
                            "parameter_initial": [ 0.0 ],
                            "parameter_longname": "live.toggle",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "live.toggle",
                            "parameter_type": 2
                        }
                    },
                    "varname": "live.toggle"
                }
            },
            {
                "box": {
                    "activebgoncolor": [ 0.0, 0.8549019607843137, 0.2823529411764706, 1.0 ],
                    "annotation": "Freeze",
                    "hint": "Freeze",
                    "id": "obj-23",
                    "maxclass": "live.toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1372.0, 32.5, 29.0, 26.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 246.0, 169.0, 45.5, 47.0 ],
                    "saved_attribute_attributes": {
                        "activebgoncolor": {
                            "expression": "themecolor.live_macro_assignment"
                        },
                        "valueof": {
                            "parameter_enum": [ "off", "on" ],
                            "parameter_initial": [ 0.0 ],
                            "parameter_longname": "live.toggle[1]",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "live.toggle",
                            "parameter_type": 2
                        }
                    },
                    "varname": "live.toggle[1]"
                }
            },
            {
                "box": {
                    "activebgoncolor": [ 0.0, 0.8549019607843137, 0.2823529411764706, 1.0 ],
                    "annotation": "Silence",
                    "hint": "Silence",
                    "id": "obj-33",
                    "maxclass": "live.toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1372.0, 73.0, 29.0, 26.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 381.0, 169.0, 45.5, 47.0 ],
                    "saved_attribute_attributes": {
                        "activebgoncolor": {
                            "expression": "themecolor.live_macro_assignment"
                        },
                        "valueof": {
                            "parameter_enum": [ "off", "on" ],
                            "parameter_initial": [ 0.0 ],
                            "parameter_longname": "live.toggle[2]",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "live.toggle",
                            "parameter_type": 2
                        }
                    },
                    "valuepopuplabel": 1,
                    "varname": "live.toggle[2]"
                }
            },
            {
                "box": {
                    "annotation": "",
                    "appearance": 2,
                    "id": "obj-18",
                    "inactivelcdcolor": [ 0.0, 0.8274509803921568, 0.5529411764705883, 1.0 ],
                    "lcdcolor": [ 0.0, 0.8549019607843137, 0.2823529411764706, 1.0 ],
                    "maxclass": "live.text",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 987.75, 76.0, 56.5, 24.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 246.0, 244.0, 101.0, 51.0 ],
                    "saved_attribute_attributes": {
                        "inactivelcdcolor": {
                            "expression": "themecolor.live_play"
                        },
                        "lcdcolor": {
                            "expression": "themecolor.live_macro_assignment"
                        },
                        "valueof": {
                            "parameter_enum": [ "val1", "val2" ],
                            "parameter_longname": "live.text",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "live.text",
                            "parameter_type": 2
                        }
                    },
                    "text": "< PREV",
                    "varname": "live.text"
                }
            },
            {
                "box": {
                    "annotation": "",
                    "appearance": 2,
                    "id": "obj-20",
                    "lcdcolor": [ 0.0, 0.8549019607843137, 0.2823529411764706, 1.0 ],
                    "maxclass": "live.text",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1047.75, 76.0, 56.5, 24.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 353.25, 244.0, 101.0, 51.0 ],
                    "saved_attribute_attributes": {
                        "lcdcolor": {
                            "expression": "themecolor.live_macro_assignment"
                        },
                        "valueof": {
                            "parameter_enum": [ "val1", "val2" ],
                            "parameter_longname": "live.text[1]",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "live.text",
                            "parameter_type": 2
                        }
                    },
                    "text": "NEXT >",
                    "varname": "live.text[1]"
                }
            },
            {
                "box": {
                    "annotation": "",
                    "appearance": 2,
                    "id": "obj-21",
                    "lcdcolor": [ 0.0, 0.8549019607843137, 0.2823529411764706, 1.0 ],
                    "maxclass": "live.text",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1047.75, 109.0, 56.5, 24.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 480.0, 244.0, 101.0, 51.0 ],
                    "saved_attribute_attributes": {
                        "lcdcolor": {
                            "expression": "themecolor.live_macro_assignment"
                        },
                        "valueof": {
                            "parameter_enum": [ "val1", "val2" ],
                            "parameter_longname": "live.text[2]",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "live.text",
                            "parameter_type": 2
                        }
                    },
                    "text": "< SPARSER",
                    "varname": "live.text[2]"
                }
            },
            {
                "box": {
                    "annotation": "",
                    "appearance": 2,
                    "id": "obj-22",
                    "lcdcolor": [ 0.0, 0.8549019607843137, 0.2823529411764706, 1.0 ],
                    "maxclass": "live.text",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 987.75, 109.0, 56.5, 24.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 588.0, 244.0, 101.0, 51.0 ],
                    "saved_attribute_attributes": {
                        "lcdcolor": {
                            "expression": "themecolor.live_macro_assignment"
                        },
                        "valueof": {
                            "parameter_enum": [ "val1", "val2" ],
                            "parameter_longname": "live.text[3]",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "live.text",
                            "parameter_type": 2
                        }
                    },
                    "text": "DENSER >",
                    "varname": "live.text[3]"
                }
            },
            {
                "box": {
                    "activebgoncolor": [ 0.0, 0.8549019607843137, 0.2823529411764706, 1.0 ],
                    "annotation": "Speak",
                    "bgcolor": [ 0.0, 0.8549019607843137, 0.2823529411764706, 1.0 ],
                    "hint": "Speak",
                    "id": "obj-24",
                    "maxclass": "live.button",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1162.5, 29.0, 32.0, 33.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 151.5, 251.0, 51.0, 52.0 ],
                    "saved_attribute_attributes": {
                        "activebgoncolor": {
                            "expression": "themecolor.live_macro_assignment"
                        },
                        "bgcolor": {
                            "expression": "themecolor.live_macro_assignment"
                        },
                        "valueof": {
                            "parameter_enum": [ "off", "on" ],
                            "parameter_longname": "live.button",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "live.button",
                            "parameter_type": 2
                        }
                    },
                    "varname": "live.button"
                }
            },
            {
                "box": {
                    "activebgoncolor": [ 0.0, 0.8549019607843137, 0.2823529411764706, 1.0 ],
                    "annotation": "Capture",
                    "bgcolor": [ 0.0, 0.8549019607843137, 0.2823529411764706, 1.0 ],
                    "hint": "Capture",
                    "id": "obj-28",
                    "maxclass": "live.button",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1162.5, 69.0, 32.0, 33.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 151.5, 316.0, 51.0, 52.0 ],
                    "saved_attribute_attributes": {
                        "activebgoncolor": {
                            "expression": "themecolor.live_macro_assignment"
                        },
                        "bgcolor": {
                            "expression": "themecolor.live_macro_assignment"
                        },
                        "valueof": {
                            "parameter_enum": [ "off", "on" ],
                            "parameter_longname": "live.button[1]",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "live.button",
                            "parameter_type": 2
                        }
                    },
                    "varname": "live.button[1]"
                }
            },
            {
                "box": {
                    "activebgoncolor": [ 0.0, 0.8549019607843137, 0.2823529411764706, 1.0 ],
                    "annotation": "End",
                    "bgcolor": [ 0.0, 0.8549019607843137, 0.2823529411764706, 1.0 ],
                    "hint": "End",
                    "id": "obj-30",
                    "maxclass": "live.button",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1162.5, 109.0, 32.0, 33.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 151.5, 388.5, 51.0, 52.0 ],
                    "saved_attribute_attributes": {
                        "activebgoncolor": {
                            "expression": "themecolor.live_macro_assignment"
                        },
                        "bgcolor": {
                            "expression": "themecolor.live_macro_assignment"
                        },
                        "valueof": {
                            "parameter_enum": [ "off", "on" ],
                            "parameter_longname": "live.button[2]",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "live.button",
                            "parameter_type": 2
                        }
                    },
                    "varname": "live.button[2]"
                }
            },
            {
                "box": {
                    "id": "obj-11",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 130.0, 180.0, 150.0, 20.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 98.0, 185.5, 56.0, 20.0 ],
                    "text": "ON/OFF"
                }
            },
            {
                "box": {
                    "fontface": 1,
                    "fontsize": 16.0,
                    "id": "obj-16",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 919.5, 38.0, 213.0, 24.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 144.0, 125.0, 213.0, 24.0 ],
                    "text": "Kleromancy Control"
                }
            },
            {
                "box": {
                    "id": "obj-6",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 135.0, 291.0, 53.0, 20.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 558.0, 125.0, 53.0, 20.0 ],
                    "text": "Chn 1/2"
                }
            },
            {
                "box": {
                    "id": "obj-26",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1206.0, 35.5, 150.0, 20.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 105.0, 267.0, 49.0, 20.0 ],
                    "text": "SPEAK"
                }
            },
            {
                "box": {
                    "id": "obj-27",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1205.5, 76.0, 150.0, 20.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 87.5, 332.0, 66.0, 20.0 ],
                    "text": "CAPTURE"
                }
            },
            {
                "box": {
                    "id": "obj-29",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1205.5, 116.0, 150.0, 20.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 119.5, 409.5, 34.0, 20.0 ],
                    "text": "END"
                }
            },
            {
                "box": {
                    "id": "obj-31",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1416.0, 35.5, 150.0, 20.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 293.0, 182.0, 58.0, 20.0 ],
                    "text": "FREEZE"
                }
            },
            {
                "box": {
                    "id": "obj-32",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1416.0, 76.0, 150.0, 20.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 430.0, 183.0, 67.0, 20.0 ],
                    "text": "SILENCE"
                }
            },
            {
                "box": {
                    "background": 1,
                    "color": [ 0.0, 0.0, 0.0, 1.0 ],
                    "id": "obj-4",
                    "ignoreclick": 1,
                    "maxclass": "mira.frame",
                    "numinlets": 0,
                    "numoutlets": 0,
                    "patching_rect": [ 1372.0, 675.0, 256.00000643730164, 182.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 84.0, 110.0, 634.3736423254013, 451.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-1",
                    "maxclass": "newobj",
                    "numinlets": 3,
                    "numoutlets": 3,
                    "outlettype": [ "bang", "bang", "" ],
                    "patching_rect": [ 872.0, 77.0, 44.0, 22.0 ],
                    "text": "sel 1 0"
                }
            },
            {
                "box": {
                    "id": "obj-2",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "int", "int", "int" ],
                    "patching_rect": [ 933.0, 120.0, 42.0, 22.0 ],
                    "text": "t 0 0 0"
                }
            },
            {
                "box": {
                    "id": "obj-3",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "int", "int", "int" ],
                    "patching_rect": [ 863.0, 120.0, 42.0, 22.0 ],
                    "text": "t 1 1 1"
                }
            },
            {
                "box": {
                    "id": "master-toggle-on-load",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 980.0, 77.0, 85.0, 22.0 ],
                    "text": "loadmess 0"
                }
            },
            {
                "box": {
                    "id": "obj-17",
                    "maxclass": "newobj",
                    "numinlets": 9,
                    "numoutlets": 0,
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
                        "rect": [ 270.0, 81.0, 1000.0, 780.0 ],
                        "visible": 1,
                        "boxes": [
                            {
                                "box": {
                                    "annotation": "Prev",
                                    "comment": "Prev",
                                    "hint": "Prev\n",
                                    "id": "obj-5",
                                    "index": 1,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 147.0, 42.0, 30.0, 30.0 ]
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-prev-press",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "bang", "" ],
                                    "patching_rect": [ 110.0, 100.0, 50.0, 22.0 ],
                                    "text": "sel 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-prev-message",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 110.0, 135.0, 65.0, 22.0 ],
                                    "text": "prev"
                                }
                            },
                            {
                                "box": {
                                    "annotation": "Next",
                                    "comment": "Next",
                                    "hint": "Next",
                                    "id": "obj-6",
                                    "index": 2,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 200.0, 42.0, 30.0, 30.0 ]
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-next-press",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "bang", "" ],
                                    "patching_rect": [ 200.0, 100.0, 50.0, 22.0 ],
                                    "text": "sel 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-next-message",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 200.0, 135.0, 65.0, 22.0 ],
                                    "text": "next"
                                }
                            },
                            {
                                "box": {
                                    "annotation": "Denser",
                                    "comment": "Denser",
                                    "hint": "Denser",
                                    "id": "obj-7",
                                    "index": 3,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 247.0, 41.0, 30.0, 30.0 ]
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-denser-press",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "bang", "" ],
                                    "patching_rect": [ 290.0, 100.0, 50.0, 22.0 ],
                                    "text": "sel 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-denser-message",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 290.0, 135.0, 65.0, 22.0 ],
                                    "text": "denser"
                                }
                            },
                            {
                                "box": {
                                    "annotation": "Sparser",
                                    "comment": "Sparser",
                                    "hint": "Sparser",
                                    "id": "obj-8",
                                    "index": 4,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 289.0, 38.0, 30.0, 30.0 ]
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-sparser-press",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "bang", "" ],
                                    "patching_rect": [ 380.0, 100.0, 50.0, 22.0 ],
                                    "text": "sel 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-sparser-message",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 380.0, 135.0, 65.0, 22.0 ],
                                    "text": "sparser"
                                }
                            },
                            {
                                "box": {
                                    "annotation": "Speak\n",
                                    "comment": "Speak",
                                    "hint": "Speak",
                                    "id": "obj-9",
                                    "index": 5,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 332.0, 40.0, 30.0, 30.0 ]
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-speak-press",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "bang", "" ],
                                    "patching_rect": [ 470.0, 100.0, 50.0, 22.0 ],
                                    "text": "sel 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-speak-message",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 470.0, 135.0, 65.0, 22.0 ],
                                    "text": "speak"
                                }
                            },
                            {
                                "box": {
                                    "annotation": "Capture\n",
                                    "comment": "Capture",
                                    "hint": "Capture",
                                    "id": "obj-10",
                                    "index": 6,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 374.0, 40.0, 30.0, 30.0 ]
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-capture-press",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "bang", "" ],
                                    "patching_rect": [ 560.0, 100.0, 50.0, 22.0 ],
                                    "text": "sel 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-capture-message",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 560.0, 135.0, 65.0, 22.0 ],
                                    "text": "capture"
                                }
                            },
                            {
                                "box": {
                                    "annotation": "Silence",
                                    "comment": "Silence",
                                    "hint": "Silence",
                                    "id": "obj-12",
                                    "index": 7,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 431.0, 40.0, 30.0, 30.0 ]
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-silence-press",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "bang", "" ],
                                    "patching_rect": [ 650.0, 100.0, 50.0, 22.0 ],
                                    "text": "sel 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-silence-message",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 650.0, 135.0, 65.0, 22.0 ],
                                    "text": "silence"
                                }
                            },
                            {
                                "box": {
                                    "annotation": "Freeze",
                                    "comment": "Freeze",
                                    "hint": "Freeze",
                                    "id": "obj-11",
                                    "index": 8,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 481.0, 40.0, 30.0, 30.0 ]
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-freeze-press",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "bang", "" ],
                                    "patching_rect": [ 740.0, 100.0, 50.0, 22.0 ],
                                    "text": "sel 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-freeze-message",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 740.0, 135.0, 65.0, 22.0 ],
                                    "text": "freeze"
                                }
                            },
                            {
                                "box": {
                                    "annotation": "End\n",
                                    "comment": "End",
                                    "hint": "End",
                                    "id": "obj-4",
                                    "index": 9,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 528.0, 40.0, 30.0, 30.0 ]
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-end-press",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "bang", "" ],
                                    "patching_rect": [ 830.0, 100.0, 50.0, 22.0 ],
                                    "text": "sel 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-end-message",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 830.0, 135.0, 65.0, 22.0 ],
                                    "text": "end"
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-cue-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "", "bang" ],
                                    "patching_rect": [ 30.0, 190.0, 50.0, 22.0 ],
                                    "text": "t s b"
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-cue-sequence",
                                    "maxclass": "newobj",
                                    "numinlets": 5,
                                    "numoutlets": 4,
                                    "outlettype": [ "int", "", "", "int" ],
                                    "patching_rect": [ 120.0, 190.0, 150.0, 22.0 ],
                                    "text": "counter 1 2147483647"
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-cue-pack",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 300.0, 190.0, 65.0, 22.0 ],
                                    "text": "pack s i"
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-cue-address",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 390.0, 190.0, 150.0, 22.0 ],
                                    "text": "prepend /euterpe/cue"
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-cue-osc-note",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 390.0, 225.0, 520.0, 20.0 ],
                                    "text": "pack s i → prepend /euterpe/cue sends OSC /euterpe/cue with ,si arguments."
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-cue-sender",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 570.0, 190.0, 190.0, 22.0 ],
                                    "text": "udpsend 127.0.0.1 9003",
                                    "varname": "mira_loopback_cue_sender_9003"
                                }
                            }
                        ],
                        "lines": [
                            {
                                "patchline": {
                                    "destination": [ "mira-cue-order", 0 ],
                                    "source": [ "mira-capture-message", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-capture-message", 0 ],
                                    "source": [ "mira-capture-press", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-cue-sender", 0 ],
                                    "source": [ "mira-cue-address", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-cue-pack", 0 ],
                                    "source": [ "mira-cue-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-cue-sequence", 0 ],
                                    "source": [ "mira-cue-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-cue-address", 0 ],
                                    "source": [ "mira-cue-pack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-cue-pack", 1 ],
                                    "source": [ "mira-cue-sequence", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-cue-order", 0 ],
                                    "source": [ "mira-denser-message", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-denser-message", 0 ],
                                    "source": [ "mira-denser-press", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-cue-order", 0 ],
                                    "source": [ "mira-end-message", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-end-message", 0 ],
                                    "source": [ "mira-end-press", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-cue-order", 0 ],
                                    "source": [ "mira-freeze-message", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-freeze-message", 0 ],
                                    "source": [ "mira-freeze-press", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-cue-order", 0 ],
                                    "source": [ "mira-next-message", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-next-message", 0 ],
                                    "source": [ "mira-next-press", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-cue-order", 0 ],
                                    "source": [ "mira-prev-message", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-prev-message", 0 ],
                                    "source": [ "mira-prev-press", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-cue-order", 0 ],
                                    "source": [ "mira-silence-message", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-silence-message", 0 ],
                                    "source": [ "mira-silence-press", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-cue-order", 0 ],
                                    "source": [ "mira-sparser-message", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-sparser-message", 0 ],
                                    "source": [ "mira-sparser-press", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-cue-order", 0 ],
                                    "source": [ "mira-speak-message", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-speak-message", 0 ],
                                    "source": [ "mira-speak-press", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-capture-press", 0 ],
                                    "source": [ "obj-10", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-freeze-press", 0 ],
                                    "source": [ "obj-11", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-silence-press", 0 ],
                                    "source": [ "obj-12", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-end-press", 0 ],
                                    "source": [ "obj-4", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-prev-press", 0 ],
                                    "source": [ "obj-5", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-next-press", 0 ],
                                    "source": [ "obj-6", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-denser-press", 0 ],
                                    "source": [ "obj-7", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-sparser-press", 0 ],
                                    "source": [ "obj-8", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "mira-speak-press", 0 ],
                                    "source": [ "obj-9", 0 ]
                                }
                            }
                        ]
                    },
                    "patching_rect": [ 583.0, 324.0, 186.0, 22.0 ],
                    "text": "p mira"
                }
            },
            {
                "box": {
                    "id": "mira-pad-prev-one",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 987.0, 140.0, 35.0, 22.0 ],
                    "text": "1"
                }
            },
            {
                "box": {
                    "id": "mira-pad-next-one",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1048.0, 140.0, 35.0, 22.0 ],
                    "text": "1"
                }
            },
            {
                "box": {
                    "id": "mira-pad-sparser-one",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1048.0, 173.0, 35.0, 22.0 ],
                    "text": "1"
                }
            },
            {
                "box": {
                    "id": "mira-pad-denser-one",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 988.0, 173.0, 35.0, 22.0 ],
                    "text": "1"
                }
            },
            {
                "box": {
                    "id": "mira-pad-speak-one",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1163.0, 64.0, 35.0, 22.0 ],
                    "text": "1"
                }
            },
            {
                "box": {
                    "id": "mira-pad-capture-one",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1163.0, 104.0, 35.0, 22.0 ],
                    "text": "1"
                }
            },
            {
                "box": {
                    "id": "mira-pad-end-one",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1163.0, 144.0, 35.0, 22.0 ],
                    "text": "1"
                }
            },
            {
                "box": {
                    "id": "master-toggle",
                    "maxclass": "toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "int" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 20.0, 160.0, 24.0, 24.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_enum": [ "off", "on" ],
                            "parameter_longname": "master_send_toggle",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "master_send_toggle",
                            "parameter_type": 2
                        }
                    },
                    "varname": "master_send_toggle"
                }
            },
            {
                "box": {
                    "id": "master-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 50.0, 162.0, 260.0, 20.0 ],
                    "text": "MASTER SEND (OFF by default)"
                }
            },
            {
                "box": {
                    "id": "monitor-toggle",
                    "maxclass": "toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "int" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 330.0, 160.0, 24.0, 24.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_enum": [ "off", "on" ],
                            "parameter_longname": "print_monitor_toggle",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "print_monitor_toggle",
                            "parameter_type": 2
                        }
                    },
                    "varname": "print_monitor_toggle"
                }
            },
            {
                "box": {
                    "id": "monitor-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 360.0, 162.0, 360.0, 20.0 ],
                    "text": "Print numeric OSC in Max Console (OFF)"
                }
            },
            {
                "box": {
                    "id": "dsp-start",
                    "linecount": 2,
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 730.0, 158.0, 55.0, 35.0 ],
                    "text": ";\rdsp start"
                }
            },
            {
                "box": {
                    "id": "dsp-start-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 825.0, 162.0, 350.0, 20.0 ],
                    "text": "Click to start DSP manually (no loadbang)"
                }
            },
            {
                "box": {
                    "id": "dsp-stop",
                    "linecount": 2,
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 730.0, 190.0, 55.0, 35.0 ],
                    "text": ";\rdsp stop"
                }
            },
            {
                "box": {
                    "id": "dsp-refresh-button",
                    "maxclass": "button",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "bang" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1180.0, 160.0, 24.0, 24.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_enum": [ "off", "on" ],
                            "parameter_longname": "refresh_dsp_values",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "refresh_dsp_values",
                            "parameter_type": 2
                        }
                    },
                    "varname": "refresh_dsp_values"
                }
            },
            {
                "box": {
                    "id": "dsp-refresh-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1210.0, 162.0, 470.0, 20.0 ],
                    "text": "After DSP start, click to refresh sample rate and the 125 ms average window"
                }
            },
            {
                "box": {
                    "id": "dspstate",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 4,
                    "outlettype": [ "int", "float", "int", "int" ],
                    "patching_rect": [ 1180.0, 195.0, 75.0, 22.0 ],
                    "text": "dspstate~"
                }
            },
            {
                "box": {
                    "id": "iac-subpatch",
                    "maxclass": "newobj",
                    "numinlets": 6,
                    "numoutlets": 2,
                    "outlettype": [ "", "" ],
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
                        "rect": [ 50.0, 50.0, 1840.0, 1360.0 ],
                        "boxes": [
                            {
                                "box": {
                                    "id": "iac-note",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 20.0, 15.0, 1050.0, 24.0 ],
                                    "text": "IAC MIDI map v1 — output OFF until owner enables the Euterpe bus and MIDI-learn."
                                }
                            },
                            {
                                "box": {
                                    "id": "iac-owner-check",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 20.0, 45.0, 1320.0, 24.0 ],
                                    "text": "OWNER CHECK: rename the IAC Driver bus to “Euterpe” in macOS Audio MIDI Setup; expected Max output port: IAC Driver Euterpe."
                                }
                            },
                            {
                                "box": {
                                    "id": "score-loopback-owner-check",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 20.0, 75.0, 1600.0, 38.0 ],
                                    "text": "udpreceive 9002 has no documented interface-binding option and listens on all interfaces. Only the 127.0.0.1 score sender is used; OWNER CHECK: restrict access with the macOS firewall."
                                }
                            },
                            {
                                "box": {
                                    "id": "mira-cue-loopback-note",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 20.0, 98.0, 1600.0, 24.0 ],
                                    "text": "Mira sends OSC /euterpe/cue ,si to 127.0.0.1:9003; meso returns /eu/status ,ifiiiiii on 9002."
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-cc-contract",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 20.0, 118.0, 1600.0, 38.0 ],
                                    "text": "Lottery In feature CCs: loudness −120..6 dBFS, brightness 0..24000 Hz, density 0..20 onsets/s (local 1 s count), onset 0..1, salience 0..1; each scales to 0..127."
                                }
                            },
                            {
                                "box": {
                                    "id": "iac-toggle",
                                    "maxclass": "toggle",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "int" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 125.0, 120.0, 24.0, 24.0 ],
                                    "varname": "iac_enable_toggle"
                                }
                            },
                            {
                                "box": {
                                    "id": "iac-toggle-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 70.0, 155.0, 50.0, 22.0 ],
                                    "text": "t i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "iac-close-select",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "bang", "" ],
                                    "patching_rect": [ 135.0, 155.0, 50.0, 22.0 ],
                                    "text": "sel 0"
                                }
                            },
                            {
                                "box": {
                                    "id": "iac-toggle-label",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 105.0, 123.0, 660.0, 22.0 ],
                                    "text": "Toggle opens the one master IAC gate; closing it releases notes first."
                                }
                            },
                            {
                                "box": {
                                    "id": "iac-close-on-load",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 200.0, 155.0, 85.0, 22.0 ],
                                    "text": "loadmess 0"
                                }
                            },
                            {
                                "box": {
                                    "id": "iac-master-gate",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 325.0, 155.0, 50.0, 22.0 ],
                                    "text": "gate 1",
                                    "varname": "iac_master_gate"
                                }
                            },
                            {
                                "box": {
                                    "comment": "",
                                    "id": "obj-7",
                                    "index": 1,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "float" ],
                                    "patching_rect": [ 20.0, 190.0, 45.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "comment": "",
                                    "id": "feature-loudness-in",
                                    "index": 2,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 20.0, 230.0, 45.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-loudness-clip",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 20.0, 270.0, 105.0, 22.0 ],
                                    "text": "clip -120. 6."
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-loudness-scale",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 20.0, 305.0, 210.0, 22.0 ],
                                    "text": "expr int(127. * ($f1 + 120.) / 126.)"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-loudness-target-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "bang" ],
                                    "patching_rect": [ 20.0, 340.0, 50.0, 22.0 ],
                                    "text": "t i b"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-loudness-slew-ms",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "int" ],
                                    "patching_rect": [ 95.0, 340.0, 55.0, 22.0 ],
                                    "text": "i 2000",
                                    "varname": "feature_loudness_slew_ms"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-loudness-target-time",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 20.0, 375.0, 65.0, 22.0 ],
                                    "text": "pack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-loudness-line",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "", "bang" ],
                                    "patching_rect": [ 20.0, 410.0, 55.0, 22.0 ],
                                    "text": "line 0."
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-loudness-speedlim",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 20.0, 445.0, 85.0, 22.0 ],
                                    "text": "speedlim 50"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-loudness-cc-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 20.0, 480.0, 90.0, 22.0 ],
                                    "text": "prepend 102"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-loudness-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 20.0, 515.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "comment": "",
                                    "id": "feature-brightness-in",
                                    "index": 3,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "int" ],
                                    "patching_rect": [ 350.0, 230.0, 45.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-brightness-clip",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 350.0, 270.0, 105.0, 22.0 ],
                                    "text": "clip 0. 24000."
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-brightness-scale",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 350.0, 305.0, 210.0, 22.0 ],
                                    "text": "expr int(127. * $f1 / 24000.)"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-brightness-target-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "bang" ],
                                    "patching_rect": [ 350.0, 340.0, 50.0, 22.0 ],
                                    "text": "t i b"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-brightness-slew-ms",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "int" ],
                                    "patching_rect": [ 425.0, 340.0, 55.0, 22.0 ],
                                    "text": "i 2000",
                                    "varname": "feature_brightness_slew_ms"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-brightness-target-time",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 350.0, 375.0, 65.0, 22.0 ],
                                    "text": "pack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-brightness-line",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "", "bang" ],
                                    "patching_rect": [ 350.0, 410.0, 55.0, 22.0 ],
                                    "text": "line 0."
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-brightness-speedlim",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 350.0, 445.0, 85.0, 22.0 ],
                                    "text": "speedlim 50"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-brightness-cc-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 350.0, 480.0, 90.0, 22.0 ],
                                    "text": "prepend 103"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-brightness-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 350.0, 515.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "comment": "",
                                    "id": "feature-density-in",
                                    "index": 4,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "int" ],
                                    "patching_rect": [ 680.0, 230.0, 45.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-density-clip",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 680.0, 270.0, 105.0, 22.0 ],
                                    "text": "clip 0. 20."
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-density-scale",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 680.0, 305.0, 210.0, 22.0 ],
                                    "text": "expr int(127. * $f1 / 20.)"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-density-target-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "bang" ],
                                    "patching_rect": [ 680.0, 340.0, 50.0, 22.0 ],
                                    "text": "t i b"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-density-slew-ms",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "int" ],
                                    "patching_rect": [ 755.0, 340.0, 55.0, 22.0 ],
                                    "text": "i 2000",
                                    "varname": "feature_density_slew_ms"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-density-target-time",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 680.0, 375.0, 65.0, 22.0 ],
                                    "text": "pack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-density-line",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "", "bang" ],
                                    "patching_rect": [ 680.0, 410.0, 55.0, 22.0 ],
                                    "text": "line 0."
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-density-speedlim",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 680.0, 445.0, 85.0, 22.0 ],
                                    "text": "speedlim 50"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-density-cc-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 680.0, 480.0, 90.0, 22.0 ],
                                    "text": "prepend 104"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-density-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 680.0, 515.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "comment": "",
                                    "id": "feature-onset-in",
                                    "index": 5,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1010.0, 230.0, 45.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-onset-clip",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1010.0, 270.0, 105.0, 22.0 ],
                                    "text": "clip 0. 1."
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-onset-scale",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1010.0, 305.0, 210.0, 22.0 ],
                                    "text": "expr int(127. * $f1)"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-onset-target-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "bang" ],
                                    "patching_rect": [ 1010.0, 340.0, 50.0, 22.0 ],
                                    "text": "t i b"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-onset-slew-ms",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "int" ],
                                    "patching_rect": [ 1085.0, 340.0, 55.0, 22.0 ],
                                    "text": "i 2000",
                                    "varname": "feature_onset_slew_ms"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-onset-target-time",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1010.0, 375.0, 65.0, 22.0 ],
                                    "text": "pack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-onset-line",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "", "bang" ],
                                    "patching_rect": [ 1010.0, 410.0, 55.0, 22.0 ],
                                    "text": "line 0."
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-onset-speedlim",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1010.0, 445.0, 85.0, 22.0 ],
                                    "text": "speedlim 50"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-onset-cc-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1010.0, 480.0, 90.0, 22.0 ],
                                    "text": "prepend 105"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-onset-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1010.0, 515.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "comment": "",
                                    "id": "feature-salience-in",
                                    "index": 6,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "int" ],
                                    "patching_rect": [ 1340.0, 230.0, 45.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-salience-clip",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1340.0, 270.0, 105.0, 22.0 ],
                                    "text": "clip 0. 1."
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-salience-scale",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1340.0, 305.0, 210.0, 22.0 ],
                                    "text": "expr int(127. * $f1)"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-salience-target-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "bang" ],
                                    "patching_rect": [ 1340.0, 340.0, 50.0, 22.0 ],
                                    "text": "t i b"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-salience-slew-ms",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "int" ],
                                    "patching_rect": [ 1415.0, 340.0, 55.0, 22.0 ],
                                    "text": "i 2000",
                                    "varname": "feature_salience_slew_ms"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-salience-target-time",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1340.0, 375.0, 65.0, 22.0 ],
                                    "text": "pack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-salience-line",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "", "bang" ],
                                    "patching_rect": [ 1340.0, 410.0, 55.0, 22.0 ],
                                    "text": "line 0."
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-salience-speedlim",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1340.0, 445.0, 85.0, 22.0 ],
                                    "text": "speedlim 50"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-salience-cc-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1340.0, 480.0, 90.0, 22.0 ],
                                    "text": "prepend 106"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-salience-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1340.0, 515.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "normal-cc-output-gate",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1260.0, 155.0, 55.0, 22.0 ],
                                    "text": "gate 1",
                                    "varname": "normal_cc_output_gate"
                                }
                            },
                            {
                                "box": {
                                    "id": "normal-cc-open-on-load",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1260.0, 185.0, 85.0, 22.0 ],
                                    "text": "loadmess 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-receiver",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 20.0, 600.0, 145.0, 22.0 ],
                                    "saved_object_attributes": {
                                        "port": 9002
                                    },
                                    "text": "udpreceive 9002",
                                    "varname": "score_receiver_9002"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-address-route",
                                    "maxclass": "newobj",
                                    "numinlets": 10,
                                    "numoutlets": 10,
                                    "outlettype": [ "", "", "", "", "", "", "", "", "", "" ],
                                    "patching_rect": [ 190.0, 600.0, 640.0, 22.0 ],
                                    "text": "route /eu/note /eu/cc /eu/slew /eu/heartbeat /eu/alloff /eu/capture /eu/status /eu/learn /eu/learn_note"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-note-channel-route",
                                    "maxclass": "newobj",
                                    "numinlets": 7,
                                    "numoutlets": 7,
                                    "outlettype": [ "", "", "", "", "", "", "" ],
                                    "patching_rect": [ 190.0, 650.0, 260.0, 22.0 ],
                                    "text": "route 1 2 3 4 5 6"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-1-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 20.0, 695.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-1-range-expr",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 20.0, 730.0, 390.0, 22.0 ],
                                    "text": "expr ($i1 >= 0 && $i1 <= 127 && $i2 >= 0 && $i2 <= 127)"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-1-validation-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 20.0, 765.0, 50.0, 22.0 ],
                                    "text": "t i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-1-pack",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 20.0, 800.0, 65.0, 22.0 ],
                                    "text": "pack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-1-validation-gate",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 20.0, 835.0, 55.0, 22.0 ],
                                    "text": "gate 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-1-channel-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 20.0, 870.0, 95.0, 22.0 ],
                                    "text": "prepend 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-1-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 20.0, 905.0, 100.0, 22.0 ],
                                    "text": "prepend note"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-2-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 295.0, 695.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-2-range-expr",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 295.0, 730.0, 390.0, 22.0 ],
                                    "text": "expr ($i1 >= 0 && $i1 <= 127 && $i2 >= 0 && $i2 <= 127)"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-2-validation-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 295.0, 765.0, 50.0, 22.0 ],
                                    "text": "t i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-2-pack",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 295.0, 800.0, 65.0, 22.0 ],
                                    "text": "pack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-2-validation-gate",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 295.0, 835.0, 55.0, 22.0 ],
                                    "text": "gate 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-2-channel-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 295.0, 870.0, 95.0, 22.0 ],
                                    "text": "prepend 2"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-2-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 295.0, 905.0, 100.0, 22.0 ],
                                    "text": "prepend note"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-3-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 570.0, 695.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-3-range-expr",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 570.0, 730.0, 390.0, 22.0 ],
                                    "text": "expr ($i1 >= 0 && $i1 <= 127 && $i2 >= 0 && $i2 <= 127)"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-3-validation-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 570.0, 765.0, 50.0, 22.0 ],
                                    "text": "t i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-3-pack",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 570.0, 800.0, 65.0, 22.0 ],
                                    "text": "pack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-3-validation-gate",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 570.0, 835.0, 55.0, 22.0 ],
                                    "text": "gate 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-3-channel-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 570.0, 870.0, 95.0, 22.0 ],
                                    "text": "prepend 3"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-3-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 570.0, 905.0, 100.0, 22.0 ],
                                    "text": "prepend note"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-4-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 845.0, 695.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-4-range-expr",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 845.0, 730.0, 390.0, 22.0 ],
                                    "text": "expr ($i1 >= 0 && $i1 <= 127 && $i2 >= 0 && $i2 <= 127)"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-4-validation-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 845.0, 765.0, 50.0, 22.0 ],
                                    "text": "t i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-4-pack",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 845.0, 800.0, 65.0, 22.0 ],
                                    "text": "pack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-4-validation-gate",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 845.0, 835.0, 55.0, 22.0 ],
                                    "text": "gate 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-4-channel-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 845.0, 870.0, 95.0, 22.0 ],
                                    "text": "prepend 4"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-4-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 845.0, 905.0, 100.0, 22.0 ],
                                    "text": "prepend note"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-5-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 1120.0, 695.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-5-range-expr",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1120.0, 730.0, 390.0, 22.0 ],
                                    "text": "expr ($i1 >= 0 && $i1 <= 127 && $i2 >= 0 && $i2 <= 127)"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-5-validation-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 1120.0, 765.0, 50.0, 22.0 ],
                                    "text": "t i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-5-pack",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1120.0, 800.0, 65.0, 22.0 ],
                                    "text": "pack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-5-validation-gate",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1120.0, 835.0, 55.0, 22.0 ],
                                    "text": "gate 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-5-channel-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1120.0, 870.0, 95.0, 22.0 ],
                                    "text": "prepend 5"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-5-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1120.0, 905.0, 100.0, 22.0 ],
                                    "text": "prepend note"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-6-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 1395.0, 695.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-6-range-expr",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1395.0, 730.0, 390.0, 22.0 ],
                                    "text": "expr ($i1 >= 0 && $i1 <= 127 && $i2 >= 0 && $i2 <= 127)"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-6-validation-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 1395.0, 765.0, 50.0, 22.0 ],
                                    "text": "t i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-6-pack",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1395.0, 800.0, 65.0, 22.0 ],
                                    "text": "pack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-6-validation-gate",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1395.0, 835.0, 55.0, 22.0 ],
                                    "text": "gate 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-6-channel-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1395.0, 870.0, 95.0, 22.0 ],
                                    "text": "prepend 6"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-6-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1395.0, 905.0, 100.0, 22.0 ],
                                    "text": "prepend note"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-map-route",
                                    "maxclass": "newobj",
                                    "numinlets": 15,
                                    "numoutlets": 15,
                                    "outlettype": [ "", "", "", "", "", "", "", "", "", "", "", "", "", "", "" ],
                                    "patching_rect": [ 500.0, 650.0, 700.0, 22.0 ],
                                    "text": "route 8 9 10 11 15 16 17 18 19 107 108 109 110 111"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-8-range",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 500.0, 695.0, 75.0, 22.0 ],
                                    "text": "split 0 127"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-8-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 500.0, 730.0, 90.0, 22.0 ],
                                    "text": "prepend 8"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-8-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 500.0, 765.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-9-range",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 680.0, 695.0, 75.0, 22.0 ],
                                    "text": "split 0 127"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-9-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 680.0, 730.0, 90.0, 22.0 ],
                                    "text": "prepend 9"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-9-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 680.0, 765.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-10-range",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 860.0, 695.0, 75.0, 22.0 ],
                                    "text": "split 0 127"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-10-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 860.0, 730.0, 90.0, 22.0 ],
                                    "text": "prepend 10"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-10-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 860.0, 765.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-11-range",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 1040.0, 695.0, 75.0, 22.0 ],
                                    "text": "split 0 127"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-11-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1040.0, 730.0, 90.0, 22.0 ],
                                    "text": "prepend 11"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-11-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1040.0, 765.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-15-range",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 1220.0, 695.0, 75.0, 22.0 ],
                                    "text": "split 0 127"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-15-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1220.0, 730.0, 90.0, 22.0 ],
                                    "text": "prepend 15"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-15-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1220.0, 765.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-16-range",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 1400.0, 695.0, 75.0, 22.0 ],
                                    "text": "split 0 127"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-16-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1400.0, 730.0, 90.0, 22.0 ],
                                    "text": "prepend 16"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-16-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1400.0, 765.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-17-range",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 1580.0, 695.0, 75.0, 22.0 ],
                                    "text": "split 0 127"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-17-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1580.0, 730.0, 90.0, 22.0 ],
                                    "text": "prepend 17"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-17-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1580.0, 765.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-18-range",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 500.0, 805.0, 75.0, 22.0 ],
                                    "text": "split 0 127"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-18-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 500.0, 840.0, 90.0, 22.0 ],
                                    "text": "prepend 18"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-18-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 500.0, 875.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-19-range",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 680.0, 805.0, 75.0, 22.0 ],
                                    "text": "split 0 127"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-19-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 680.0, 840.0, 90.0, 22.0 ],
                                    "text": "prepend 19"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-19-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 680.0, 875.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-107-range",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 860.0, 805.0, 75.0, 22.0 ],
                                    "text": "split 0 127"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-107-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 860.0, 840.0, 90.0, 22.0 ],
                                    "text": "prepend 107"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-107-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 860.0, 875.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-108-range",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 1040.0, 805.0, 75.0, 22.0 ],
                                    "text": "split 0 127"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-108-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1040.0, 840.0, 90.0, 22.0 ],
                                    "text": "prepend 108"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-108-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1040.0, 875.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-109-range",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 1220.0, 805.0, 75.0, 22.0 ],
                                    "text": "split 0 127"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-109-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1220.0, 840.0, 90.0, 22.0 ],
                                    "text": "prepend 109"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-109-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1220.0, 875.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-110-range",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 1400.0, 805.0, 75.0, 22.0 ],
                                    "text": "split 0 127"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-110-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1400.0, 840.0, 90.0, 22.0 ],
                                    "text": "prepend 110"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-110-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1400.0, 875.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-111-range",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 1580.0, 805.0, 75.0, 22.0 ],
                                    "text": "split 0 127"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-111-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1580.0, 840.0, 90.0, 22.0 ],
                                    "text": "prepend 111"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-111-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1580.0, 875.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-slew-map-route",
                                    "maxclass": "newobj",
                                    "numinlets": 20,
                                    "numoutlets": 20,
                                    "outlettype": [ "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "" ],
                                    "patching_rect": [ 20.0, 980.0, 900.0, 22.0 ],
                                    "text": "route 8 9 10 11 15 16 17 18 19 102 103 104 105 106 107 108 109 110 111"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-loudness-slew-select",
                                    "maxclass": "newobj",
                                    "numinlets": 6,
                                    "numoutlets": 6,
                                    "outlettype": [ "bang", "bang", "bang", "bang", "bang", "" ],
                                    "patching_rect": [ 20.0, 1020.0, 240.0, 22.0 ],
                                    "text": "sel 1. 1.5. 2. 3. 5."
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-loudness-slew-ms-message-1000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 20.0, 1055.0, 45.0, 22.0 ],
                                    "text": "1000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-loudness-slew-ms-message-1500",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 75.0, 1055.0, 45.0, 22.0 ],
                                    "text": "1500"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-loudness-slew-ms-message-2000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 130.0, 1055.0, 45.0, 22.0 ],
                                    "text": "2000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-loudness-slew-ms-message-3000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 185.0, 1055.0, 45.0, 22.0 ],
                                    "text": "3000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-loudness-slew-ms-message-5000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 240.0, 1055.0, 45.0, 22.0 ],
                                    "text": "5000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-brightness-slew-select",
                                    "maxclass": "newobj",
                                    "numinlets": 6,
                                    "numoutlets": 6,
                                    "outlettype": [ "bang", "bang", "bang", "bang", "bang", "" ],
                                    "patching_rect": [ 350.0, 1020.0, 240.0, 22.0 ],
                                    "text": "sel 1. 1.5. 2. 3. 5."
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-brightness-slew-ms-message-1000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 350.0, 1055.0, 45.0, 22.0 ],
                                    "text": "1000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-brightness-slew-ms-message-1500",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 405.0, 1055.0, 45.0, 22.0 ],
                                    "text": "1500"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-brightness-slew-ms-message-2000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 460.0, 1055.0, 45.0, 22.0 ],
                                    "text": "2000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-brightness-slew-ms-message-3000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 515.0, 1055.0, 45.0, 22.0 ],
                                    "text": "3000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-brightness-slew-ms-message-5000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 570.0, 1055.0, 45.0, 22.0 ],
                                    "text": "5000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-density-slew-select",
                                    "maxclass": "newobj",
                                    "numinlets": 6,
                                    "numoutlets": 6,
                                    "outlettype": [ "bang", "bang", "bang", "bang", "bang", "" ],
                                    "patching_rect": [ 680.0, 1020.0, 240.0, 22.0 ],
                                    "text": "sel 1. 1.5. 2. 3. 5."
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-density-slew-ms-message-1000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 680.0, 1055.0, 45.0, 22.0 ],
                                    "text": "1000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-density-slew-ms-message-1500",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 735.0, 1055.0, 45.0, 22.0 ],
                                    "text": "1500"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-density-slew-ms-message-2000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 790.0, 1055.0, 45.0, 22.0 ],
                                    "text": "2000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-density-slew-ms-message-3000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 845.0, 1055.0, 45.0, 22.0 ],
                                    "text": "3000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-density-slew-ms-message-5000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 900.0, 1055.0, 45.0, 22.0 ],
                                    "text": "5000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-onset-slew-select",
                                    "maxclass": "newobj",
                                    "numinlets": 6,
                                    "numoutlets": 6,
                                    "outlettype": [ "bang", "bang", "bang", "bang", "bang", "" ],
                                    "patching_rect": [ 1010.0, 1020.0, 240.0, 22.0 ],
                                    "text": "sel 1. 1.5. 2. 3. 5."
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-onset-slew-ms-message-1000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1010.0, 1055.0, 45.0, 22.0 ],
                                    "text": "1000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-onset-slew-ms-message-1500",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1065.0, 1055.0, 45.0, 22.0 ],
                                    "text": "1500"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-onset-slew-ms-message-2000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1120.0, 1055.0, 45.0, 22.0 ],
                                    "text": "2000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-onset-slew-ms-message-3000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1175.0, 1055.0, 45.0, 22.0 ],
                                    "text": "3000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-onset-slew-ms-message-5000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1230.0, 1055.0, 45.0, 22.0 ],
                                    "text": "5000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-salience-slew-select",
                                    "maxclass": "newobj",
                                    "numinlets": 6,
                                    "numoutlets": 6,
                                    "outlettype": [ "bang", "bang", "bang", "bang", "bang", "" ],
                                    "patching_rect": [ 1340.0, 1020.0, 240.0, 22.0 ],
                                    "text": "sel 1. 1.5. 2. 3. 5."
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-salience-slew-ms-message-1000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1340.0, 1055.0, 45.0, 22.0 ],
                                    "text": "1000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-salience-slew-ms-message-1500",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1395.0, 1055.0, 45.0, 22.0 ],
                                    "text": "1500"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-salience-slew-ms-message-2000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1450.0, 1055.0, 45.0, 22.0 ],
                                    "text": "2000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-salience-slew-ms-message-3000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1505.0, 1055.0, 45.0, 22.0 ],
                                    "text": "3000"
                                }
                            },
                            {
                                "box": {
                                    "id": "feature-salience-slew-ms-message-5000",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1560.0, 1055.0, 45.0, 22.0 ],
                                    "text": "5000"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-request-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 20.0, 1090.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-request-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "", "" ],
                                    "patching_rect": [ 110.0, 1090.0, 45.0, 22.0 ],
                                    "text": "t l l"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-request-store-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 170.0, 1090.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-request-check-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 260.0, 1090.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-request-range",
                                    "linecount": 3,
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 350.0, 1090.0, 700.0, 22.0 ],
                                    "text": "expr (($i1 == 8 || $i1 == 9 || $i1 == 10 || $i1 == 11 || $i1 == 15 || $i1 == 16 || $i1 == 17 || $i1 == 18 || $i1 == 19 || $i1 == 102 || $i1 == 103 || $i1 == 104 || $i1 == 105 || $i1 == 106 || $i1 == 107 || $i1 == 108 || $i1 == 109 || $i1 == 110 || $i1 == 111) && $i2 >= 1 && $i2 <= 20)"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-request-valid",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "bang", "" ],
                                    "patching_rect": [ 1070.0, 1090.0, 45.0, 22.0 ],
                                    "text": "sel 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-current-cc",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "int" ],
                                    "patching_rect": [ 170.0, 1125.0, 45.0, 22.0 ],
                                    "text": "i 0"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-current-seconds",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "int" ],
                                    "patching_rect": [ 230.0, 1125.0, 45.0, 22.0 ],
                                    "text": "i 0"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-request-start",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 3,
                                    "outlettype": [ "bang", "bang", "bang" ],
                                    "patching_rect": [ 1130.0, 1090.0, 55.0, 22.0 ],
                                    "text": "t b b b"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-duration-ms",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 230.0, 1160.0, 150.0, 22.0 ],
                                    "text": "expr int($i1 * 1000)"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-duration-delay",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "bang" ],
                                    "patching_rect": [ 390.0, 1160.0, 85.0, 22.0 ],
                                    "text": "delay 10000"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-run",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 4,
                                    "outlettype": [ "bang", "bang", "bang", "bang" ],
                                    "patching_rect": [ 1220.0, 1090.0, 65.0, 22.0 ],
                                    "text": "t b b b b"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-timers-stop",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1290.0, 1090.0, 45.0, 22.0 ],
                                    "text": "stop"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-normal-cc-close",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1345.0, 1090.0, 35.0, 22.0 ],
                                    "text": "0"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-sweep-message",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1390.0, 1090.0, 150.0, 22.0 ],
                                    "text": "0, 127 1000, 0 1000"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-timers-start",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "bang", "bang" ],
                                    "patching_rect": [ 1550.0, 1090.0, 45.0, 22.0 ],
                                    "text": "t b b"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-metro-on",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1605.0, 1090.0, 35.0, 22.0 ],
                                    "text": "1"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-sweep-metro",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "bang" ],
                                    "patching_rect": [ 1650.0, 1090.0, 90.0, 22.0 ],
                                    "text": "metro 2000"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-sweep-line",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 2,
                                    "outlettype": [ "", "bang" ],
                                    "patching_rect": [ 1390.0, 1130.0, 55.0, 22.0 ],
                                    "text": "line 0."
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-sweep-value-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "bang", "int" ],
                                    "patching_rect": [ 1550.0, 1130.0, 45.0, 22.0 ],
                                    "text": "t b i"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-sweep-cc-store",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "int" ],
                                    "patching_rect": [ 1610.0, 1130.0, 45.0, 22.0 ],
                                    "text": "i 0"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-sweep-pack",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1670.0, 1130.0, 60.0, 22.0 ],
                                    "text": "pack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-sweep-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1740.0, 1130.0, 90.0, 22.0 ],
                                    "text": "prepend cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-sweep-rate-limit",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1450.0, 1130.0, 85.0, 22.0 ],
                                    "text": "speedlim 50"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-finish",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 3,
                                    "outlettype": [ "bang", "bang", "bang" ],
                                    "patching_rect": [ 1220.0, 1170.0, 55.0, 22.0 ],
                                    "text": "t b b b"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-normal-cc-open",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1345.0, 1170.0, 35.0, 22.0 ],
                                    "text": "1"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-sweep-zero",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1390.0, 1170.0, 35.0, 22.0 ],
                                    "text": "0"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-request-pack",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 20.0, 1055.0, 60.0, 22.0 ],
                                    "text": "pack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-note-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 20.0, 1210.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-note-channel-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 3,
                                    "outlettype": [ "int", "int", "int" ],
                                    "patching_rect": [ 70.0, 1245.0, 55.0, 22.0 ],
                                    "text": "t i i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-note-range",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 110.0, 1210.0, 650.0, 22.0 ],
                                    "text": "expr (($i1 == 1 || $i1 == 2 || $i1 == 3 || $i1 == 4 || $i1 == 5 || $i1 == 6) && $i2 >= 0 && $i2 <= 127)"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-note-valid",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "bang", "" ],
                                    "patching_rect": [ 780.0, 1210.0, 45.0, 22.0 ],
                                    "text": "sel 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-note-on-channel",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "int" ],
                                    "patching_rect": [ 840.0, 1245.0, 45.0, 22.0 ],
                                    "text": "i 0"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-note-off-channel",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "int" ],
                                    "patching_rect": [ 900.0, 1245.0, 45.0, 22.0 ],
                                    "text": "i 0"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-note-on-pack",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 960.0, 1245.0, 75.0, 22.0 ],
                                    "text": "pack i i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-note-off-pack",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1050.0, 1245.0, 75.0, 22.0 ],
                                    "text": "pack i i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-note-on-velocity",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 960.0, 1280.0, 90.0, 22.0 ],
                                    "text": "loadmess 100"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-note-off-velocity",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1050.0, 1280.0, 85.0, 22.0 ],
                                    "text": "loadmess 0"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-note-on-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "", "bang" ],
                                    "patching_rect": [ 1140.0, 1245.0, 45.0, 22.0 ],
                                    "text": "t l b"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-note-delay",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "bang" ],
                                    "patching_rect": [ 1200.0, 1245.0, 80.0, 22.0 ],
                                    "text": "delay 1000"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-note-on-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1290.0, 1245.0, 95.0, 22.0 ],
                                    "text": "prepend note"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-note-off-type-prepend",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1390.0, 1245.0, 95.0, 22.0 ],
                                    "text": "prepend note"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-output-route",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 3,
                                    "outlettype": [ "", "", "" ],
                                    "patching_rect": [ 390.0, 1140.0, 100.0, 22.0 ],
                                    "text": "route note cc"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-note-output-channel-route",
                                    "maxclass": "newobj",
                                    "numinlets": 7,
                                    "numoutlets": 7,
                                    "outlettype": [ "", "", "", "", "", "", "" ],
                                    "patching_rect": [ 20.0, 1190.0, 260.0, 22.0 ],
                                    "text": "route 1 2 3 4 5 6"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-1-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 20.0, 1230.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-1-flush",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 20.0, 1270.0, 50.0, 22.0 ],
                                    "text": "flush",
                                    "varname": "held_notes_channel_1"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-1-noteout",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 0,
                                    "patching_rect": [ 95.0, 1270.0, 210.0, 22.0 ],
                                    "text": "noteout \"IAC Driver Euterpe\" 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-2-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 295.0, 1230.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-2-flush",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 295.0, 1270.0, 50.0, 22.0 ],
                                    "text": "flush",
                                    "varname": "held_notes_channel_2"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-2-noteout",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 0,
                                    "patching_rect": [ 370.0, 1270.0, 210.0, 22.0 ],
                                    "text": "noteout \"IAC Driver Euterpe\" 2"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-3-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 570.0, 1230.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-3-flush",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 570.0, 1270.0, 50.0, 22.0 ],
                                    "text": "flush",
                                    "varname": "held_notes_channel_3"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-3-noteout",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 0,
                                    "patching_rect": [ 645.0, 1270.0, 210.0, 22.0 ],
                                    "text": "noteout \"IAC Driver Euterpe\" 3"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-4-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 845.0, 1230.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-4-flush",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 845.0, 1270.0, 50.0, 22.0 ],
                                    "text": "flush",
                                    "varname": "held_notes_channel_4"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-4-noteout",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 0,
                                    "patching_rect": [ 920.0, 1270.0, 210.0, 22.0 ],
                                    "text": "noteout \"IAC Driver Euterpe\" 4"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-5-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 1120.0, 1230.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-5-flush",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 1120.0, 1270.0, 50.0, 22.0 ],
                                    "text": "flush",
                                    "varname": "held_notes_channel_5"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-5-noteout",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 0,
                                    "patching_rect": [ 1195.0, 1270.0, 210.0, 22.0 ],
                                    "text": "noteout \"IAC Driver Euterpe\" 5"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-6-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 1395.0, 1230.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-6-flush",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 1395.0, 1270.0, 50.0, 22.0 ],
                                    "text": "flush",
                                    "varname": "held_notes_channel_6"
                                }
                            },
                            {
                                "box": {
                                    "id": "note-output-6-noteout",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 0,
                                    "patching_rect": [ 1470.0, 1270.0, 210.0, 22.0 ],
                                    "text": "noteout \"IAC Driver Euterpe\" 6"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-unpack",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "int", "int" ],
                                    "patching_rect": [ 500.0, 1190.0, 75.0, 22.0 ],
                                    "text": "unpack i i"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-value-store",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "int" ],
                                    "patching_rect": [ 600.0, 1230.0, 45.0, 22.0 ],
                                    "text": "i 0"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-controller-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "bang", "int" ],
                                    "patching_rect": [ 660.0, 1230.0, 50.0, 22.0 ],
                                    "text": "t b i"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-channel-load",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 720.0, 1230.0, 115.0, 22.0 ],
                                    "text": "loadmess 16"
                                }
                            },
                            {
                                "box": {
                                    "id": "score-cc-ctlout",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 0,
                                    "patching_rect": [ 850.0, 1230.0, 230.0, 22.0 ],
                                    "text": "ctlout \"IAC Driver Euterpe\""
                                }
                            },
                            {
                                "box": {
                                    "id": "heartbeat-order",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [ "bang", "bang" ],
                                    "patching_rect": [ 950.0, 650.0, 50.0, 22.0 ],
                                    "text": "t b b"
                                }
                            },
                            {
                                "box": {
                                    "id": "heartbeat-stop",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1020.0, 685.0, 45.0, 22.0 ],
                                    "text": "stop"
                                }
                            },
                            {
                                "box": {
                                    "id": "heartbeat-delay",
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "bang" ],
                                    "patching_rect": [ 1090.0, 685.0, 80.0, 22.0 ],
                                    "text": "delay 3000",
                                    "varname": "meso_heartbeat_watchdog"
                                }
                            },
                            {
                                "box": {
                                    "id": "release-all",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 14,
                                    "outlettype": [ "bang", "bang", "bang", "bang", "bang", "bang", "bang", "bang", "bang", "bang", "bang", "bang", "bang", "bang" ],
                                    "patching_rect": [ 1200.0, 650.0, 300.0, 22.0 ],
                                    "text": "t b b b b b b b b b b b b b b",
                                    "varname": "release_all_notes_and_cc123"
                                }
                            },
                            {
                                "box": {
                                    "id": "learn-note-stop",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1510.0, 650.0, 45.0, 22.0 ],
                                    "text": "stop"
                                }
                            },
                            {
                                "box": {
                                    "id": "alloff-1-message",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1200.0, 730.0, 35.0, 22.0 ],
                                    "text": "0"
                                }
                            },
                            {
                                "box": {
                                    "id": "alloff-1-ctlout",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 0,
                                    "patching_rect": [ 1200.0, 765.0, 230.0, 22.0 ],
                                    "text": "ctlout \"IAC Driver Euterpe\" 123 1"
                                }
                            },
                            {
                                "box": {
                                    "id": "alloff-2-message",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1310.0, 730.0, 35.0, 22.0 ],
                                    "text": "0"
                                }
                            },
                            {
                                "box": {
                                    "id": "alloff-2-ctlout",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 0,
                                    "patching_rect": [ 1310.0, 765.0, 230.0, 22.0 ],
                                    "text": "ctlout \"IAC Driver Euterpe\" 123 2"
                                }
                            },
                            {
                                "box": {
                                    "id": "alloff-3-message",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1420.0, 730.0, 35.0, 22.0 ],
                                    "text": "0"
                                }
                            },
                            {
                                "box": {
                                    "id": "alloff-3-ctlout",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 0,
                                    "patching_rect": [ 1420.0, 765.0, 230.0, 22.0 ],
                                    "text": "ctlout \"IAC Driver Euterpe\" 123 3"
                                }
                            },
                            {
                                "box": {
                                    "id": "alloff-4-message",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1530.0, 730.0, 35.0, 22.0 ],
                                    "text": "0"
                                }
                            },
                            {
                                "box": {
                                    "id": "alloff-4-ctlout",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 0,
                                    "patching_rect": [ 1530.0, 765.0, 230.0, 22.0 ],
                                    "text": "ctlout \"IAC Driver Euterpe\" 123 4"
                                }
                            },
                            {
                                "box": {
                                    "id": "alloff-5-message",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1640.0, 730.0, 35.0, 22.0 ],
                                    "text": "0"
                                }
                            },
                            {
                                "box": {
                                    "id": "alloff-5-ctlout",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 0,
                                    "patching_rect": [ 1640.0, 765.0, 230.0, 22.0 ],
                                    "text": "ctlout \"IAC Driver Euterpe\" 123 5"
                                }
                            },
                            {
                                "box": {
                                    "id": "alloff-6-message",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 1750.0, 730.0, 35.0, 22.0 ],
                                    "text": "0"
                                }
                            },
                            {
                                "box": {
                                    "id": "alloff-6-ctlout",
                                    "maxclass": "newobj",
                                    "numinlets": 3,
                                    "numoutlets": 0,
                                    "patching_rect": [ 1750.0, 765.0, 230.0, 22.0 ],
                                    "text": "ctlout \"IAC Driver Euterpe\" 123 6"
                                }
                            },
                            {
                                "box": {
                                    "id": "capture-task-7-stub-note",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 20.0, 1310.0, 930.0, 24.0 ],
                                    "text": "TASK 7.1 STUB — /eu/capture ,f is passed to this unconnected outlet only; no recording is implemented."
                                }
                            },
                            {
                                "box": {
                                    "comment": "",
                                    "id": "capture-task-7-stub-outlet",
                                    "index": 1,
                                    "maxclass": "outlet",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 20.0, 1340.0, 45.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "comment": "Meso /eu/status OSC summary",
                                    "id": "meso-status-outlet",
                                    "index": 2,
                                    "maxclass": "outlet",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 20.0, 1380.0, 35.0, 22.0 ]
                                }
                            }
                        ],
                        "lines": [
                            {
                                "patchline": {
                                    "destination": [ "alloff-1-ctlout", 0 ],
                                    "source": [ "alloff-1-message", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "alloff-2-ctlout", 0 ],
                                    "source": [ "alloff-2-message", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "alloff-3-ctlout", 0 ],
                                    "source": [ "alloff-3-message", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "alloff-4-ctlout", 0 ],
                                    "source": [ "alloff-4-message", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "alloff-5-ctlout", 0 ],
                                    "source": [ "alloff-5-message", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "alloff-6-ctlout", 0 ],
                                    "source": [ "alloff-6-message", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-type-prepend", 0 ],
                                    "source": [ "feature-brightness-cc-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-scale", 0 ],
                                    "source": [ "feature-brightness-clip", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-clip", 0 ],
                                    "source": [ "feature-brightness-in", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-speedlim", 0 ],
                                    "source": [ "feature-brightness-line", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-target-order", 0 ],
                                    "source": [ "feature-brightness-scale", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-target-time", 1 ],
                                    "source": [ "feature-brightness-slew-ms", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-slew-ms", 1 ],
                                    "source": [ "feature-brightness-slew-ms-message-1000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-slew-ms", 1 ],
                                    "source": [ "feature-brightness-slew-ms-message-1500", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-slew-ms", 1 ],
                                    "source": [ "feature-brightness-slew-ms-message-2000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-slew-ms", 1 ],
                                    "source": [ "feature-brightness-slew-ms-message-3000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-slew-ms", 1 ],
                                    "source": [ "feature-brightness-slew-ms-message-5000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-slew-ms-message-1000", 0 ],
                                    "source": [ "feature-brightness-slew-select", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-slew-ms-message-1500", 0 ],
                                    "source": [ "feature-brightness-slew-select", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-slew-ms-message-2000", 0 ],
                                    "source": [ "feature-brightness-slew-select", 2 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-slew-ms-message-3000", 0 ],
                                    "source": [ "feature-brightness-slew-select", 3 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-slew-ms-message-5000", 0 ],
                                    "source": [ "feature-brightness-slew-select", 4 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-cc-prepend", 0 ],
                                    "source": [ "feature-brightness-speedlim", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-slew-ms", 0 ],
                                    "source": [ "feature-brightness-target-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-target-time", 0 ],
                                    "source": [ "feature-brightness-target-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-line", 0 ],
                                    "source": [ "feature-brightness-target-time", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "feature-brightness-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-type-prepend", 0 ],
                                    "source": [ "feature-density-cc-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-scale", 0 ],
                                    "source": [ "feature-density-clip", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-clip", 0 ],
                                    "source": [ "feature-density-in", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-speedlim", 0 ],
                                    "source": [ "feature-density-line", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-target-order", 0 ],
                                    "source": [ "feature-density-scale", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-target-time", 1 ],
                                    "source": [ "feature-density-slew-ms", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-slew-ms", 1 ],
                                    "source": [ "feature-density-slew-ms-message-1000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-slew-ms", 1 ],
                                    "source": [ "feature-density-slew-ms-message-1500", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-slew-ms", 1 ],
                                    "source": [ "feature-density-slew-ms-message-2000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-slew-ms", 1 ],
                                    "source": [ "feature-density-slew-ms-message-3000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-slew-ms", 1 ],
                                    "source": [ "feature-density-slew-ms-message-5000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-slew-ms-message-1000", 0 ],
                                    "source": [ "feature-density-slew-select", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-slew-ms-message-1500", 0 ],
                                    "source": [ "feature-density-slew-select", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-slew-ms-message-2000", 0 ],
                                    "source": [ "feature-density-slew-select", 2 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-slew-ms-message-3000", 0 ],
                                    "source": [ "feature-density-slew-select", 3 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-slew-ms-message-5000", 0 ],
                                    "source": [ "feature-density-slew-select", 4 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-cc-prepend", 0 ],
                                    "source": [ "feature-density-speedlim", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-slew-ms", 0 ],
                                    "source": [ "feature-density-target-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-target-time", 0 ],
                                    "source": [ "feature-density-target-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-line", 0 ],
                                    "source": [ "feature-density-target-time", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "feature-density-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-type-prepend", 0 ],
                                    "source": [ "feature-loudness-cc-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-scale", 0 ],
                                    "source": [ "feature-loudness-clip", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-clip", 0 ],
                                    "source": [ "feature-loudness-in", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-speedlim", 0 ],
                                    "source": [ "feature-loudness-line", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-target-order", 0 ],
                                    "source": [ "feature-loudness-scale", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-target-time", 1 ],
                                    "source": [ "feature-loudness-slew-ms", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-slew-ms", 1 ],
                                    "source": [ "feature-loudness-slew-ms-message-1000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-slew-ms", 1 ],
                                    "source": [ "feature-loudness-slew-ms-message-1500", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-slew-ms", 1 ],
                                    "source": [ "feature-loudness-slew-ms-message-2000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-slew-ms", 1 ],
                                    "source": [ "feature-loudness-slew-ms-message-3000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-slew-ms", 1 ],
                                    "source": [ "feature-loudness-slew-ms-message-5000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-slew-ms-message-1000", 0 ],
                                    "source": [ "feature-loudness-slew-select", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-slew-ms-message-1500", 0 ],
                                    "source": [ "feature-loudness-slew-select", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-slew-ms-message-2000", 0 ],
                                    "source": [ "feature-loudness-slew-select", 2 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-slew-ms-message-3000", 0 ],
                                    "source": [ "feature-loudness-slew-select", 3 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-slew-ms-message-5000", 0 ],
                                    "source": [ "feature-loudness-slew-select", 4 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-cc-prepend", 0 ],
                                    "source": [ "feature-loudness-speedlim", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-slew-ms", 0 ],
                                    "source": [ "feature-loudness-target-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-target-time", 0 ],
                                    "source": [ "feature-loudness-target-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-line", 0 ],
                                    "source": [ "feature-loudness-target-time", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "feature-loudness-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-type-prepend", 0 ],
                                    "source": [ "feature-onset-cc-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-scale", 0 ],
                                    "source": [ "feature-onset-clip", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-clip", 0 ],
                                    "source": [ "feature-onset-in", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-speedlim", 0 ],
                                    "source": [ "feature-onset-line", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-target-order", 0 ],
                                    "source": [ "feature-onset-scale", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-target-time", 1 ],
                                    "source": [ "feature-onset-slew-ms", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-slew-ms", 1 ],
                                    "source": [ "feature-onset-slew-ms-message-1000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-slew-ms", 1 ],
                                    "source": [ "feature-onset-slew-ms-message-1500", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-slew-ms", 1 ],
                                    "source": [ "feature-onset-slew-ms-message-2000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-slew-ms", 1 ],
                                    "source": [ "feature-onset-slew-ms-message-3000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-slew-ms", 1 ],
                                    "source": [ "feature-onset-slew-ms-message-5000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-slew-ms-message-1000", 0 ],
                                    "source": [ "feature-onset-slew-select", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-slew-ms-message-1500", 0 ],
                                    "source": [ "feature-onset-slew-select", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-slew-ms-message-2000", 0 ],
                                    "source": [ "feature-onset-slew-select", 2 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-slew-ms-message-3000", 0 ],
                                    "source": [ "feature-onset-slew-select", 3 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-slew-ms-message-5000", 0 ],
                                    "source": [ "feature-onset-slew-select", 4 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-cc-prepend", 0 ],
                                    "source": [ "feature-onset-speedlim", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-slew-ms", 0 ],
                                    "source": [ "feature-onset-target-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-target-time", 0 ],
                                    "source": [ "feature-onset-target-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-line", 0 ],
                                    "source": [ "feature-onset-target-time", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "feature-onset-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-type-prepend", 0 ],
                                    "source": [ "feature-salience-cc-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-scale", 0 ],
                                    "source": [ "feature-salience-clip", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-clip", 0 ],
                                    "source": [ "feature-salience-in", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-speedlim", 0 ],
                                    "source": [ "feature-salience-line", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-target-order", 0 ],
                                    "source": [ "feature-salience-scale", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-target-time", 1 ],
                                    "source": [ "feature-salience-slew-ms", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-slew-ms", 1 ],
                                    "source": [ "feature-salience-slew-ms-message-1000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-slew-ms", 1 ],
                                    "source": [ "feature-salience-slew-ms-message-1500", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-slew-ms", 1 ],
                                    "source": [ "feature-salience-slew-ms-message-2000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-slew-ms", 1 ],
                                    "source": [ "feature-salience-slew-ms-message-3000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-slew-ms", 1 ],
                                    "source": [ "feature-salience-slew-ms-message-5000", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-slew-ms-message-1000", 0 ],
                                    "source": [ "feature-salience-slew-select", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-slew-ms-message-1500", 0 ],
                                    "source": [ "feature-salience-slew-select", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-slew-ms-message-2000", 0 ],
                                    "source": [ "feature-salience-slew-select", 2 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-slew-ms-message-3000", 0 ],
                                    "source": [ "feature-salience-slew-select", 3 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-slew-ms-message-5000", 0 ],
                                    "source": [ "feature-salience-slew-select", 4 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-cc-prepend", 0 ],
                                    "source": [ "feature-salience-speedlim", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-slew-ms", 0 ],
                                    "source": [ "feature-salience-target-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-target-time", 0 ],
                                    "source": [ "feature-salience-target-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-line", 0 ],
                                    "source": [ "feature-salience-target-time", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "feature-salience-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "release-all", 0 ],
                                    "source": [ "heartbeat-delay", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "heartbeat-delay", 0 ],
                                    "source": [ "heartbeat-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "heartbeat-stop", 0 ],
                                    "source": [ "heartbeat-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "heartbeat-delay", 0 ],
                                    "source": [ "heartbeat-stop", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "iac-master-gate", 0 ],
                                    "source": [ "iac-close-on-load", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "release-all", 0 ],
                                    "source": [ "iac-close-select", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-output-route", 0 ],
                                    "source": [ "iac-master-gate", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "iac-toggle-order", 0 ],
                                    "source": [ "iac-toggle", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "iac-close-select", 0 ],
                                    "source": [ "iac-toggle-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "iac-master-gate", 0 ],
                                    "source": [ "iac-toggle-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-sweep-cc-store", 1 ],
                                    "source": [ "learn-current-cc", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-duration-ms", 0 ],
                                    "source": [ "learn-current-seconds", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-finish", 0 ],
                                    "source": [ "learn-duration-delay", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-duration-delay", 1 ],
                                    "source": [ "learn-duration-ms", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-normal-cc-open", 0 ],
                                    "source": [ "learn-finish", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-sweep-zero", 0 ],
                                    "source": [ "learn-finish", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-timers-stop", 0 ],
                                    "source": [ "learn-finish", 2 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-sweep-metro", 0 ],
                                    "source": [ "learn-metro-on", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 0 ],
                                    "source": [ "learn-normal-cc-close", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 0 ],
                                    "source": [ "learn-normal-cc-open", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-off-channel", 1 ],
                                    "source": [ "learn-note-channel-order", 2 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-on-channel", 1 ],
                                    "source": [ "learn-note-channel-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-range", 0 ],
                                    "source": [ "learn-note-channel-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-off-channel", 0 ],
                                    "source": [ "learn-note-delay", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-off-pack", 0 ],
                                    "source": [ "learn-note-off-channel", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-off-type-prepend", 0 ],
                                    "source": [ "learn-note-off-pack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "iac-master-gate", 1 ],
                                    "source": [ "learn-note-off-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-off-pack", 2 ],
                                    "source": [ "learn-note-off-velocity", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-on-pack", 0 ],
                                    "source": [ "learn-note-on-channel", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-delay", 0 ],
                                    "source": [ "learn-note-on-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-on-type-prepend", 0 ],
                                    "source": [ "learn-note-on-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-on-order", 0 ],
                                    "source": [ "learn-note-on-pack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "iac-master-gate", 1 ],
                                    "source": [ "learn-note-on-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-on-pack", 2 ],
                                    "source": [ "learn-note-on-velocity", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-valid", 0 ],
                                    "source": [ "learn-note-range", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-delay", 0 ],
                                    "source": [ "learn-note-stop", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-channel-order", 0 ],
                                    "source": [ "learn-note-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-off-pack", 1 ],
                                    "order": 0,
                                    "source": [ "learn-note-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-on-pack", 1 ],
                                    "order": 1,
                                    "source": [ "learn-note-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-range", 1 ],
                                    "order": 2,
                                    "source": [ "learn-note-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-on-channel", 0 ],
                                    "source": [ "learn-note-valid", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-request-range", 1 ],
                                    "source": [ "learn-request-check-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-request-range", 0 ],
                                    "source": [ "learn-request-check-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-request-check-unpack", 0 ],
                                    "source": [ "learn-request-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-request-store-unpack", 0 ],
                                    "source": [ "learn-request-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-request-order", 0 ],
                                    "source": [ "learn-request-pack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-request-valid", 0 ],
                                    "source": [ "learn-request-range", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-current-cc", 0 ],
                                    "source": [ "learn-request-start", 2 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-current-seconds", 0 ],
                                    "source": [ "learn-request-start", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-run", 0 ],
                                    "source": [ "learn-request-start", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-current-cc", 1 ],
                                    "source": [ "learn-request-store-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-current-seconds", 1 ],
                                    "source": [ "learn-request-store-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-request-pack", 1 ],
                                    "source": [ "learn-request-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-request-pack", 0 ],
                                    "source": [ "learn-request-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-request-start", 0 ],
                                    "source": [ "learn-request-valid", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-normal-cc-close", 0 ],
                                    "source": [ "learn-run", 2 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-sweep-message", 0 ],
                                    "source": [ "learn-run", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-timers-start", 0 ],
                                    "source": [ "learn-run", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-timers-stop", 0 ],
                                    "source": [ "learn-run", 3 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-sweep-pack", 0 ],
                                    "source": [ "learn-sweep-cc-store", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-sweep-rate-limit", 0 ],
                                    "source": [ "learn-sweep-line", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-sweep-line", 0 ],
                                    "source": [ "learn-sweep-message", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-sweep-message", 0 ],
                                    "source": [ "learn-sweep-metro", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-sweep-type-prepend", 0 ],
                                    "source": [ "learn-sweep-pack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-sweep-value-order", 0 ],
                                    "source": [ "learn-sweep-rate-limit", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "iac-master-gate", 1 ],
                                    "source": [ "learn-sweep-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-sweep-cc-store", 0 ],
                                    "source": [ "learn-sweep-value-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-sweep-pack", 1 ],
                                    "source": [ "learn-sweep-value-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-sweep-line", 0 ],
                                    "source": [ "learn-sweep-zero", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-duration-delay", 0 ],
                                    "source": [ "learn-timers-start", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-metro-on", 0 ],
                                    "source": [ "learn-timers-start", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-duration-delay", 0 ],
                                    "order": 2,
                                    "source": [ "learn-timers-stop", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-sweep-line", 0 ],
                                    "order": 1,
                                    "source": [ "learn-timers-stop", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-sweep-metro", 0 ],
                                    "order": 0,
                                    "source": [ "learn-timers-stop", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 0 ],
                                    "source": [ "normal-cc-open-on-load", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "iac-master-gate", 1 ],
                                    "source": [ "normal-cc-output-gate", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-1-type-prepend", 0 ],
                                    "source": [ "note-1-channel-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-1-validation-gate", 1 ],
                                    "source": [ "note-1-pack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-1-validation-gate", 0 ],
                                    "source": [ "note-1-range-expr", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "iac-master-gate", 1 ],
                                    "source": [ "note-1-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-1-pack", 1 ],
                                    "order": 1,
                                    "source": [ "note-1-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-1-range-expr", 1 ],
                                    "order": 0,
                                    "source": [ "note-1-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-1-validation-order", 0 ],
                                    "source": [ "note-1-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-1-channel-prepend", 0 ],
                                    "source": [ "note-1-validation-gate", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-1-pack", 0 ],
                                    "source": [ "note-1-validation-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-1-range-expr", 0 ],
                                    "source": [ "note-1-validation-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-2-type-prepend", 0 ],
                                    "source": [ "note-2-channel-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-2-validation-gate", 1 ],
                                    "source": [ "note-2-pack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-2-validation-gate", 0 ],
                                    "source": [ "note-2-range-expr", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "iac-master-gate", 1 ],
                                    "source": [ "note-2-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-2-pack", 1 ],
                                    "order": 1,
                                    "source": [ "note-2-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-2-range-expr", 1 ],
                                    "order": 0,
                                    "source": [ "note-2-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-2-validation-order", 0 ],
                                    "source": [ "note-2-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-2-channel-prepend", 0 ],
                                    "source": [ "note-2-validation-gate", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-2-pack", 0 ],
                                    "source": [ "note-2-validation-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-2-range-expr", 0 ],
                                    "source": [ "note-2-validation-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-3-type-prepend", 0 ],
                                    "source": [ "note-3-channel-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-3-validation-gate", 1 ],
                                    "source": [ "note-3-pack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-3-validation-gate", 0 ],
                                    "source": [ "note-3-range-expr", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "iac-master-gate", 1 ],
                                    "source": [ "note-3-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-3-pack", 1 ],
                                    "order": 1,
                                    "source": [ "note-3-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-3-range-expr", 1 ],
                                    "order": 0,
                                    "source": [ "note-3-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-3-validation-order", 0 ],
                                    "source": [ "note-3-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-3-channel-prepend", 0 ],
                                    "source": [ "note-3-validation-gate", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-3-pack", 0 ],
                                    "source": [ "note-3-validation-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-3-range-expr", 0 ],
                                    "source": [ "note-3-validation-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-4-type-prepend", 0 ],
                                    "source": [ "note-4-channel-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-4-validation-gate", 1 ],
                                    "source": [ "note-4-pack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-4-validation-gate", 0 ],
                                    "source": [ "note-4-range-expr", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "iac-master-gate", 1 ],
                                    "source": [ "note-4-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-4-pack", 1 ],
                                    "order": 1,
                                    "source": [ "note-4-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-4-range-expr", 1 ],
                                    "order": 0,
                                    "source": [ "note-4-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-4-validation-order", 0 ],
                                    "source": [ "note-4-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-4-channel-prepend", 0 ],
                                    "source": [ "note-4-validation-gate", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-4-pack", 0 ],
                                    "source": [ "note-4-validation-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-4-range-expr", 0 ],
                                    "source": [ "note-4-validation-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-5-type-prepend", 0 ],
                                    "source": [ "note-5-channel-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-5-validation-gate", 1 ],
                                    "source": [ "note-5-pack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-5-validation-gate", 0 ],
                                    "source": [ "note-5-range-expr", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "iac-master-gate", 1 ],
                                    "source": [ "note-5-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-5-pack", 1 ],
                                    "order": 1,
                                    "source": [ "note-5-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-5-range-expr", 1 ],
                                    "order": 0,
                                    "source": [ "note-5-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-5-validation-order", 0 ],
                                    "source": [ "note-5-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-5-channel-prepend", 0 ],
                                    "source": [ "note-5-validation-gate", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-5-pack", 0 ],
                                    "source": [ "note-5-validation-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-5-range-expr", 0 ],
                                    "source": [ "note-5-validation-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-6-type-prepend", 0 ],
                                    "source": [ "note-6-channel-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-6-validation-gate", 1 ],
                                    "source": [ "note-6-pack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-6-validation-gate", 0 ],
                                    "source": [ "note-6-range-expr", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "iac-master-gate", 1 ],
                                    "source": [ "note-6-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-6-pack", 1 ],
                                    "order": 1,
                                    "source": [ "note-6-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-6-range-expr", 1 ],
                                    "order": 0,
                                    "source": [ "note-6-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-6-validation-order", 0 ],
                                    "source": [ "note-6-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-6-channel-prepend", 0 ],
                                    "source": [ "note-6-validation-gate", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-6-pack", 0 ],
                                    "source": [ "note-6-validation-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-6-range-expr", 0 ],
                                    "source": [ "note-6-validation-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-1-noteout", 1 ],
                                    "source": [ "note-output-1-flush", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-1-noteout", 0 ],
                                    "source": [ "note-output-1-flush", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-1-flush", 1 ],
                                    "source": [ "note-output-1-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-1-flush", 0 ],
                                    "source": [ "note-output-1-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-2-noteout", 1 ],
                                    "source": [ "note-output-2-flush", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-2-noteout", 0 ],
                                    "source": [ "note-output-2-flush", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-2-flush", 1 ],
                                    "source": [ "note-output-2-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-2-flush", 0 ],
                                    "source": [ "note-output-2-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-3-noteout", 1 ],
                                    "source": [ "note-output-3-flush", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-3-noteout", 0 ],
                                    "source": [ "note-output-3-flush", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-3-flush", 1 ],
                                    "source": [ "note-output-3-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-3-flush", 0 ],
                                    "source": [ "note-output-3-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-4-noteout", 1 ],
                                    "source": [ "note-output-4-flush", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-4-noteout", 0 ],
                                    "source": [ "note-output-4-flush", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-4-flush", 1 ],
                                    "source": [ "note-output-4-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-4-flush", 0 ],
                                    "source": [ "note-output-4-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-5-noteout", 1 ],
                                    "source": [ "note-output-5-flush", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-5-noteout", 0 ],
                                    "source": [ "note-output-5-flush", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-5-flush", 1 ],
                                    "source": [ "note-output-5-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-5-flush", 0 ],
                                    "source": [ "note-output-5-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-6-noteout", 1 ],
                                    "source": [ "note-output-6-flush", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-6-noteout", 0 ],
                                    "source": [ "note-output-6-flush", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-6-flush", 1 ],
                                    "source": [ "note-output-6-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-6-flush", 0 ],
                                    "source": [ "note-output-6-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "iac-toggle", 0 ],
                                    "source": [ "obj-7", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "alloff-1-message", 0 ],
                                    "source": [ "release-all", 6 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "alloff-2-message", 0 ],
                                    "source": [ "release-all", 7 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "alloff-3-message", 0 ],
                                    "source": [ "release-all", 8 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "alloff-4-message", 0 ],
                                    "source": [ "release-all", 9 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "alloff-5-message", 0 ],
                                    "source": [ "release-all", 10 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "alloff-6-message", 0 ],
                                    "source": [ "release-all", 11 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-finish", 0 ],
                                    "source": [ "release-all", 12 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-stop", 0 ],
                                    "source": [ "release-all", 13 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-1-flush", 0 ],
                                    "source": [ "release-all", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-2-flush", 0 ],
                                    "source": [ "release-all", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-3-flush", 0 ],
                                    "source": [ "release-all", 2 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-4-flush", 0 ],
                                    "source": [ "release-all", 3 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-5-flush", 0 ],
                                    "source": [ "release-all", 4 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-6-flush", 0 ],
                                    "source": [ "release-all", 5 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "capture-task-7-stub-outlet", 0 ],
                                    "source": [ "score-address-route", 5 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "heartbeat-order", 0 ],
                                    "source": [ "score-address-route", 3 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-note-unpack", 0 ],
                                    "source": [ "score-address-route", 8 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "learn-request-unpack", 0 ],
                                    "source": [ "score-address-route", 7 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "meso-status-outlet", 0 ],
                                    "source": [ "score-address-route", 6 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "release-all", 0 ],
                                    "source": [ "score-address-route", 4 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-map-route", 0 ],
                                    "source": [ "score-address-route", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-note-channel-route", 0 ],
                                    "source": [ "score-address-route", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-slew-map-route", 0 ],
                                    "source": [ "score-address-route", 2 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-10-type-prepend", 0 ],
                                    "source": [ "score-cc-10-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-10-prepend", 0 ],
                                    "source": [ "score-cc-10-range", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "score-cc-10-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-107-type-prepend", 0 ],
                                    "source": [ "score-cc-107-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-107-prepend", 0 ],
                                    "source": [ "score-cc-107-range", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "score-cc-107-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-108-type-prepend", 0 ],
                                    "source": [ "score-cc-108-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-108-prepend", 0 ],
                                    "source": [ "score-cc-108-range", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "score-cc-108-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-109-type-prepend", 0 ],
                                    "source": [ "score-cc-109-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-109-prepend", 0 ],
                                    "source": [ "score-cc-109-range", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "score-cc-109-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-11-type-prepend", 0 ],
                                    "source": [ "score-cc-11-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-11-prepend", 0 ],
                                    "source": [ "score-cc-11-range", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "score-cc-11-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-110-type-prepend", 0 ],
                                    "source": [ "score-cc-110-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-110-prepend", 0 ],
                                    "source": [ "score-cc-110-range", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "score-cc-110-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-111-type-prepend", 0 ],
                                    "source": [ "score-cc-111-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-111-prepend", 0 ],
                                    "source": [ "score-cc-111-range", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "score-cc-111-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-15-type-prepend", 0 ],
                                    "source": [ "score-cc-15-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-15-prepend", 0 ],
                                    "source": [ "score-cc-15-range", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "score-cc-15-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-16-type-prepend", 0 ],
                                    "source": [ "score-cc-16-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-16-prepend", 0 ],
                                    "source": [ "score-cc-16-range", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "score-cc-16-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-17-type-prepend", 0 ],
                                    "source": [ "score-cc-17-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-17-prepend", 0 ],
                                    "source": [ "score-cc-17-range", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "score-cc-17-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-18-type-prepend", 0 ],
                                    "source": [ "score-cc-18-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-18-prepend", 0 ],
                                    "source": [ "score-cc-18-range", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "score-cc-18-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-19-type-prepend", 0 ],
                                    "source": [ "score-cc-19-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-19-prepend", 0 ],
                                    "source": [ "score-cc-19-range", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "score-cc-19-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-8-type-prepend", 0 ],
                                    "source": [ "score-cc-8-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-8-prepend", 0 ],
                                    "source": [ "score-cc-8-range", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "score-cc-8-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-9-type-prepend", 0 ],
                                    "source": [ "score-cc-9-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-9-prepend", 0 ],
                                    "source": [ "score-cc-9-range", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "normal-cc-output-gate", 1 ],
                                    "source": [ "score-cc-9-type-prepend", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-ctlout", 2 ],
                                    "source": [ "score-cc-channel-load", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-ctlout", 1 ],
                                    "source": [ "score-cc-controller-order", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-value-store", 0 ],
                                    "source": [ "score-cc-controller-order", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-10-range", 0 ],
                                    "source": [ "score-cc-map-route", 2 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-107-range", 0 ],
                                    "source": [ "score-cc-map-route", 9 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-108-range", 0 ],
                                    "source": [ "score-cc-map-route", 10 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-109-range", 0 ],
                                    "source": [ "score-cc-map-route", 11 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-11-range", 0 ],
                                    "source": [ "score-cc-map-route", 3 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-110-range", 0 ],
                                    "source": [ "score-cc-map-route", 12 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-111-range", 0 ],
                                    "source": [ "score-cc-map-route", 13 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-15-range", 0 ],
                                    "source": [ "score-cc-map-route", 4 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-16-range", 0 ],
                                    "source": [ "score-cc-map-route", 5 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-17-range", 0 ],
                                    "source": [ "score-cc-map-route", 6 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-18-range", 0 ],
                                    "source": [ "score-cc-map-route", 7 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-19-range", 0 ],
                                    "source": [ "score-cc-map-route", 8 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-8-range", 0 ],
                                    "source": [ "score-cc-map-route", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-9-range", 0 ],
                                    "source": [ "score-cc-map-route", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-controller-order", 0 ],
                                    "source": [ "score-cc-unpack", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-value-store", 1 ],
                                    "source": [ "score-cc-unpack", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-ctlout", 0 ],
                                    "source": [ "score-cc-value-store", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-1-unpack", 0 ],
                                    "source": [ "score-note-channel-route", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-2-unpack", 0 ],
                                    "source": [ "score-note-channel-route", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-3-unpack", 0 ],
                                    "source": [ "score-note-channel-route", 2 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-4-unpack", 0 ],
                                    "source": [ "score-note-channel-route", 3 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-5-unpack", 0 ],
                                    "source": [ "score-note-channel-route", 4 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-6-unpack", 0 ],
                                    "source": [ "score-note-channel-route", 5 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-1-unpack", 0 ],
                                    "source": [ "score-note-output-channel-route", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-2-unpack", 0 ],
                                    "source": [ "score-note-output-channel-route", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-3-unpack", 0 ],
                                    "source": [ "score-note-output-channel-route", 2 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-4-unpack", 0 ],
                                    "source": [ "score-note-output-channel-route", 3 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-5-unpack", 0 ],
                                    "source": [ "score-note-output-channel-route", 4 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "note-output-6-unpack", 0 ],
                                    "source": [ "score-note-output-channel-route", 5 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-cc-unpack", 0 ],
                                    "source": [ "score-output-route", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-note-output-channel-route", 0 ],
                                    "source": [ "score-output-route", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "score-address-route", 0 ],
                                    "source": [ "score-receiver", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-brightness-slew-select", 0 ],
                                    "source": [ "score-slew-map-route", 10 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-density-slew-select", 0 ],
                                    "source": [ "score-slew-map-route", 11 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-loudness-slew-select", 0 ],
                                    "source": [ "score-slew-map-route", 9 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-onset-slew-select", 0 ],
                                    "source": [ "score-slew-map-route", 12 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "feature-salience-slew-select", 0 ],
                                    "source": [ "score-slew-map-route", 13 ]
                                }
                            }
                        ]
                    },
                    "patching_rect": [ 1420.0, 140.0, 230.0, 22.0 ],
                    "text": "p iac-midi-score-OFF"
                }
            },
            {
                "box": {
                    "comment": "Meso /eu/status OSC summary for later Mira displays",
                    "id": "meso-status-outlet",
                    "index": 0,
                    "maxclass": "outlet",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1746.0, 155.0, 35.0, 22.0 ]
                }
            },
            {
                "box": {
                    "id": "iac-parent-label",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1420.0, 180.0, 298.0, 33.0 ],
                    "text": "Map v1; IAC MIDI output is closed until owner opens it."
                }
            },
            {
                "box": {
                    "id": "lottery-heading",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 215.0, 520.0, 20.0 ],
                    "text": "LOTTERY IN MIC (source 0)"
                }
            },
            {
                "box": {
                    "id": "lottery-adc",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "signal", "signal" ],
                    "patching_rect": [ 20.0, 250.0, 100.0, 22.0 ],
                    "text": "adc~ 1 2",
                    "varname": "lottery_adc"
                }
            },
            {
                "box": {
                    "id": "lottery-channel-1-meter",
                    "maxclass": "meter~",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "orientation": 2,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 135.0, 250.0, 65.0, 22.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 535.0, 143.0, 47.0, 74.0 ]
                }
            },
            {
                "box": {
                    "id": "lottery-channel-2-meter",
                    "maxclass": "meter~",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "orientation": 2,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 210.0, 250.0, 65.0, 22.0 ],
                    "presentation": 1,
                    "presentation_rect": [ 588.0, 143.0, 45.0, 73.5 ]
                }
            },
            {
                "box": {
                    "id": "lottery-sum",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "signal" ],
                    "patching_rect": [ 20.0, 282.0, 40.0, 22.0 ],
                    "text": "+~"
                }
            },
            {
                "box": {
                    "id": "lottery-half",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "signal" ],
                    "patching_rect": [ 20.0, 312.0, 55.0, 22.0 ],
                    "text": "*~ 0.5"
                }
            },
            {
                "box": {
                    "id": "lottery-selector",
                    "maxclass": "newobj",
                    "numinlets": 4,
                    "numoutlets": 1,
                    "outlettype": [ "signal" ],
                    "patching_rect": [ 20.0, 350.0, 95.0, 22.0 ],
                    "text": "selector~ 3 3",
                    "varname": "lottery_channel_select"
                }
            },
            {
                "box": {
                    "id": "lottery-selected-meter",
                    "maxclass": "meter~",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 135.0, 350.0, 65.0, 22.0 ]
                }
            },
            {
                "box": {
                    "id": "lottery-select-1",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 20.0, 385.0, 35.0, 22.0 ],
                    "text": "1"
                }
            },
            {
                "box": {
                    "id": "lottery-select-1-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 60.0, 385.0, 150.0, 20.0 ],
                    "text": "Select channel 1"
                }
            },
            {
                "box": {
                    "id": "lottery-select-2",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 175.0, 385.0, 35.0, 22.0 ],
                    "text": "2"
                }
            },
            {
                "box": {
                    "id": "lottery-select-2-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 215.0, 385.0, 150.0, 20.0 ],
                    "text": "Select channel 2"
                }
            },
            {
                "box": {
                    "id": "lottery-select-3",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 330.0, 385.0, 35.0, 22.0 ],
                    "text": "3"
                }
            },
            {
                "box": {
                    "id": "lottery-select-3-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 370.0, 385.0, 150.0, 20.0 ],
                    "text": "Select sum / 2 (default)"
                }
            },
            {
                "box": {
                    "id": "lottery-meter-labels",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 285.0, 250.0, 300.0, 20.0 ],
                    "text": "Ch 1 / Ch 2 / selected signal meters (display only)"
                }
            },
            {
                "box": {
                    "id": "lottery-selector-note",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 285.0, 282.0, 360.0, 20.0 ],
                    "text": "3 selects the phase-safe mono average: (ch 1 + ch 2) / 2."
                }
            },
            {
                "box": {
                    "id": "lottery-sigmund",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "float", "float" ],
                    "patching_rect": [ 20.0, 430.0, 130.0, 22.0 ],
                    "text": "sigmund~ pitch env",
                    "varname": "lottery_sigmund"
                }
            },
            {
                "box": {
                    "id": "lottery-zerox",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "signal", "signal" ],
                    "patching_rect": [ 345.0, 430.0, 60.0, 22.0 ],
                    "text": "zerox~"
                }
            },
            {
                "box": {
                    "id": "lottery-pitch-normalize",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 20.0, 470.0, 311.0, 22.0 ],
                    "text": "expr ($f1 < 0.) * -1. + ($f1 >= 0.) * min(127.\\, max(0.\\, $f1))"
                }
            },
            {
                "box": {
                    "id": "lottery-pitch-store",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 20.0, 500.0, 45.0, 22.0 ],
                    "text": "f -1."
                }
            },
            {
                "box": {
                    "id": "lottery-env-offset-add",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 175.0, 470.0, 65.0, 22.0 ],
                    "text": "+ -100."
                }
            },
            {
                "box": {
                    "id": "lottery-env-offset-load",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 175.0, 500.0, 100.0, 22.0 ],
                    "text": "loadmess -100."
                }
            },
            {
                "box": {
                    "format": 6,
                    "id": "lottery-env-offset-number",
                    "maxclass": "flonum",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "bang" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 285.0, 500.0, 60.0, 22.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_invisible": 1,
                            "parameter_longname": "lottery_env_offset",
                            "parameter_modmode": 0,
                            "parameter_shortname": "lottery_env_offset",
                            "parameter_type": 3
                        }
                    },
                    "varname": "lottery_env_offset"
                }
            },
            {
                "box": {
                    "id": "lottery-env-offset-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 350.0, 500.0, 190.0, 20.0 ],
                    "text": "Editable env dBFS offset"
                }
            },
            {
                "box": {
                    "id": "lottery-loudness-clip",
                    "maxclass": "newobj",
                    "numinlets": 3,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 175.0, 530.0, 95.0, 22.0 ],
                    "text": "clip -120. 6."
                }
            },
            {
                "box": {
                    "id": "lottery-loudness-store",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 175.0, 560.0, 55.0, 22.0 ],
                    "text": "f -120."
                }
            },
            {
                "box": {
                    "id": "lottery-env-dbfs-store",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 285.0, 560.0, 55.0, 22.0 ],
                    "text": "f -120."
                }
            },
            {
                "box": {
                    "format": 6,
                    "id": "lottery-env-dbfs-display",
                    "maxclass": "flonum",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "bang" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 285.0, 590.0, 60.0, 22.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_invisible": 1,
                            "parameter_longname": "lottery_env_dbfs_display",
                            "parameter_modmode": 0,
                            "parameter_shortname": "lottery_env_dbfs_display",
                            "parameter_type": 3
                        }
                    },
                    "varname": "lottery_env_dbfs_display"
                }
            },
            {
                "box": {
                    "id": "lottery-env-dbfs-display-load",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 350.0, 620.0, 105.0, 22.0 ],
                    "text": "loadmess -120."
                }
            },
            {
                "box": {
                    "id": "lottery-env-dbfs-display-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 350.0, 590.0, 190.0, 20.0 ],
                    "text": "dBFS (display only)"
                }
            },
            {
                "box": {
                    "id": "lottery-onset-frame-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "float", "bang" ],
                    "patching_rect": [ 175.0, 605.0, 55.0, 22.0 ],
                    "text": "t f b"
                }
            },
            {
                "box": {
                    "id": "lottery-onset-floor",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 175.0, 635.0, 45.0, 22.0 ],
                    "text": "f -120."
                }
            },
            {
                "box": {
                    "format": 6,
                    "id": "lottery-onset-threshold-number",
                    "maxclass": "flonum",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "bang" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 280.0, 605.0, 60.0, 22.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_invisible": 1,
                            "parameter_longname": "lottery_onset_rise_db",
                            "parameter_modmode": 0,
                            "parameter_shortname": "lottery_onset_rise_db",
                            "parameter_type": 3
                        }
                    },
                    "varname": "lottery_onset_rise_db"
                }
            },
            {
                "box": {
                    "id": "lottery-onset-threshold-load",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 280.0, 635.0, 90.0, 22.0 ],
                    "text": "loadmess 6."
                }
            },
            {
                "box": {
                    "id": "lottery-onset-threshold-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 345.0, 605.0, 210.0, 20.0 ],
                    "text": "Editable rise dB (default 6)"
                }
            },
            {
                "box": {
                    "id": "lottery-onset-env-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "float", "float" ],
                    "patching_rect": [ 175.0, 665.0, 50.0, 22.0 ],
                    "text": "t f f"
                }
            },
            {
                "box": {
                    "id": "lottery-onset-current",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 175.0, 695.0, 55.0, 22.0 ],
                    "text": "f -120."
                }
            },
            {
                "box": {
                    "id": "lottery-onset-detect-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "float", "bang" ],
                    "patching_rect": [ 245.0, 665.0, 50.0, 22.0 ],
                    "text": "t f b"
                }
            },
            {
                "box": {
                    "id": "lottery-onset-detect-inputs",
                    "maxclass": "newobj",
                    "numinlets": 3,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 245.0, 695.0, 100.0, 22.0 ],
                    "text": "pack f f f"
                }
            },
            {
                "box": {
                    "id": "lottery-onset-rise-test",
                    "maxclass": "newobj",
                    "numinlets": 3,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 245.0, 725.0, 180.0, 22.0 ],
                    "text": "expr ($f1 - $f2) > $f3"
                }
            },
            {
                "box": {
                    "id": "lottery-onset-floor-inputs",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 465.0, 665.0, 75.0, 22.0 ],
                    "text": "pack f f"
                }
            },
            {
                "box": {
                    "id": "lottery-onset-floor-next",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 465.0, 695.0, 180.0, 22.0 ],
                    "text": "expr min($f1\\, $f2 + 1.)"
                }
            },
            {
                "box": {
                    "id": "lottery-onset-floor-label",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 665.0, 695.0, 430.0, 33.0 ],
                    "text": "Floor follows falls immediately and rises 1 dB per 125 ms frame; onset resets it to the current envelope."
                }
            },
            {
                "box": {
                    "id": "lottery-onset-select",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 2,
                    "outlettype": [ "bang", "" ],
                    "patching_rect": [ 245.0, 755.0, 50.0, 22.0 ],
                    "text": "sel 1"
                }
            },
            {
                "box": {
                    "id": "lottery-onset-one",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 245.0, 785.0, 35.0, 22.0 ],
                    "text": "1"
                }
            },
            {
                "box": {
                    "id": "lottery-onset-hold",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 245.0, 815.0, 80.0, 22.0 ],
                    "text": "speedlim 80"
                }
            },
            {
                "box": {
                    "id": "lottery-onset-latch",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "int" ],
                    "patching_rect": [ 245.0, 845.0, 45.0, 22.0 ],
                    "text": "i 0",
                    "varname": "lottery_onset_latch"
                }
            },
            {
                "box": {
                    "id": "lottery-crossings-average",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "signal" ],
                    "patching_rect": [ 345.0, 470.0, 120.0, 22.0 ],
                    "text": "average~ 192000",
                    "varname": "lottery_crossings_frame_average"
                }
            },
            {
                "box": {
                    "id": "lottery-snapshot",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 345.0, 500.0, 75.0, 22.0 ],
                    "text": "snapshot~"
                }
            },
            {
                "box": {
                    "id": "lottery-brightness-inputs",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 345.0, 530.0, 75.0, 22.0 ],
                    "text": "pak f f"
                }
            },
            {
                "box": {
                    "id": "lottery-brightness-rate",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 345.0, 560.0, 180.0, 22.0 ],
                    "text": "expr $f1 * $f2 / 2."
                }
            },
            {
                "box": {
                    "id": "lottery-brightness-clip",
                    "maxclass": "newobj",
                    "numinlets": 3,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 345.0, 590.0, 100.0, 22.0 ],
                    "text": "clip 0. 24000."
                }
            },
            {
                "box": {
                    "id": "lottery-brightness-window-samples",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 780.0, 470.0, 150.0, 22.0 ],
                    "text": "expr int($f1 * 0.125)"
                }
            },
            {
                "box": {
                    "id": "lottery-brightness-accumulation-label",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 780.0, 530.0, 520.0, 33.0 ],
                    "text": "zerox~ right outlet emits positive unit impulses; average~'s default bipolar mode averages crossings over 0.125 × sample-rate samples. Frequency = mean/sample × sample rate / 2."
                }
            },
            {
                "box": {
                    "id": "lottery-metro",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "bang" ],
                    "patching_rect": [ 520.0, 950.0, 80.0, 22.0 ],
                    "text": "metro 125",
                    "varname": "lottery_metro"
                }
            },
            {
                "box": {
                    "id": "lottery-sample-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 5,
                    "outlettype": [ "bang", "bang", "bang", "bang", "bang" ],
                    "patching_rect": [ 520.0, 980.0, 100.0, 22.0 ],
                    "text": "t b b b b b"
                }
            },
            {
                "box": {
                    "id": "lottery-pitch-env-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "bang", "bang" ],
                    "patching_rect": [ 520.0, 1010.0, 50.0, 22.0 ],
                    "text": "t b b"
                }
            },
            {
                "box": {
                    "id": "lottery-counter",
                    "maxclass": "newobj",
                    "numinlets": 5,
                    "numoutlets": 4,
                    "outlettype": [ "int", "", "", "int" ],
                    "patching_rect": [ 520.0, 1040.0, 150.0, 22.0 ],
                    "text": "counter 1 2147483647",
                    "varname": "lottery_sequence"
                }
            },
            {
                "box": {
                    "id": "lottery-source-constant",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 680.0, 1040.0, 95.0, 22.0 ],
                    "text": "loadmess 0"
                }
            },
            {
                "box": {
                    "id": "lottery-feature-pack",
                    "maxclass": "newobj",
                    "numinlets": 7,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 520.0, 1070.0, 165.0, 22.0 ],
                    "text": "pack i i f f i f f",
                    "varname": "lottery_feature_pack"
                }
            },
            {
                "box": {
                    "id": "lottery-send-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "bang", "" ],
                    "patching_rect": [ 520.0, 1100.0, 45.0, 22.0 ],
                    "text": "t b l"
                }
            },
            {
                "box": {
                    "id": "lottery-prepend",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 520.0, 1130.0, 190.0, 22.0 ],
                    "text": "prepend /euterpe/features",
                    "varname": "lottery_osc_prepend"
                }
            },
            {
                "box": {
                    "id": "lottery-monitor-gate",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 520.0, 1160.0, 55.0, 22.0 ],
                    "text": "gate 1"
                }
            },
            {
                "box": {
                    "id": "lottery-monitor-close-on-load",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 740.0, 1160.0, 85.0, 22.0 ],
                    "text": "loadmess 0"
                }
            },
            {
                "box": {
                    "id": "lottery-onset-reset",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 740.0, 1100.0, 35.0, 22.0 ],
                    "text": "0"
                }
            },
            {
                "box": {
                    "id": "lottery-onset-read-reset-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "bang", "bang" ],
                    "patching_rect": [ 790.0, 1100.0, 50.0, 22.0 ],
                    "text": "t b b"
                }
            },
            {
                "box": {
                    "id": "lottery-salience-pair",
                    "maxclass": "newobj",
                    "numinlets": 4,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 175.0, 875.0, 110.0, 22.0 ],
                    "text": "pack f f f f"
                }
            },
            {
                "box": {
                    "format": 6,
                    "id": "lottery-salience-gate-number",
                    "maxclass": "flonum",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "bang" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 500.0, 875.0, 60.0, 22.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_invisible": 1,
                            "parameter_longname": "lottery_salience_gate_dbfs",
                            "parameter_modmode": 0,
                            "parameter_shortname": "lottery_salience_gate_dbfs",
                            "parameter_type": 3
                        }
                    },
                    "varname": "lottery_salience_gate_dbfs"
                }
            },
            {
                "box": {
                    "id": "lottery-salience-gate-load",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 500.0, 905.0, 100.0, 22.0 ],
                    "text": "loadmess -60."
                }
            },
            {
                "box": {
                    "id": "lottery-salience-gate-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 565.0, 875.0, 300.0, 20.0 ],
                    "text": "Editable salience floor (default -60 dBFS)"
                }
            },
            {
                "box": {
                    "id": "lottery-pitch-stability-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "float", "float" ],
                    "patching_rect": [ 175.0, 805.0, 90.0, 22.0 ],
                    "text": "t f f"
                }
            },
            {
                "box": {
                    "id": "lottery-pitch-change",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "int" ],
                    "patching_rect": [ 175.0, 905.0, 45.0, 22.0 ],
                    "text": "-"
                }
            },
            {
                "box": {
                    "id": "lottery-pitch-change-initial",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 230.0, 905.0, 95.0, 22.0 ],
                    "text": "loadmess -1."
                }
            },
            {
                "box": {
                    "id": "lottery-salience",
                    "maxclass": "newobj",
                    "numinlets": 4,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 175.0, 935.0, 430.0, 22.0 ],
                    "text": "expr ($f1 >= 0. && $f2 >= $f3) * max(0.\\, 1. - (abs($f4) / 0.5))"
                }
            },
            {
                "box": {
                    "id": "lottery-density-counter",
                    "maxclass": "newobj",
                    "numinlets": 5,
                    "numoutlets": 4,
                    "outlettype": [ "int", "", "", "int" ],
                    "patching_rect": [ 620.0, 1250.0, 110.0, 22.0 ],
                    "text": "counter 0 20"
                }
            },
            {
                "box": {
                    "id": "lottery-density-value",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "int" ],
                    "patching_rect": [ 750.0, 1250.0, 45.0, 22.0 ],
                    "text": "i 0",
                    "varname": "lottery_onsets_per_second"
                }
            },
            {
                "box": {
                    "id": "lottery-density-clock",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "bang" ],
                    "patching_rect": [ 620.0, 1290.0, 80.0, 22.0 ],
                    "text": "metro 1000"
                }
            },
            {
                "box": {
                    "id": "lottery-density-clock-start",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 710.0, 1290.0, 85.0, 22.0 ],
                    "text": "loadmess 1"
                }
            },
            {
                "box": {
                    "id": "lottery-density-clock-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "bang", "bang" ],
                    "patching_rect": [ 620.0, 1325.0, 50.0, 22.0 ],
                    "text": "t b b"
                }
            },
            {
                "box": {
                    "id": "lottery-density-reset",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 710.0, 1325.0, 35.0, 22.0 ],
                    "text": "0"
                }
            },
            {
                "box": {
                    "id": "lottery-density-note",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 800.0, 1250.0, 494.0, 33.0 ],
                    "text": "Density is the local Lottery In accepted onset count in a one-second bucket (0–20 onsets/s)."
                }
            },
            {
                "box": {
                    "id": "voice-heading",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 820.0, 215.0, 520.0, 20.0 ],
                    "text": "OUTPUT TAP (analysis only; source 1)"
                }
            },
            {
                "box": {
                    "id": "voice-adc",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "signal", "signal" ],
                    "patching_rect": [ 820.0, 250.0, 100.0, 22.0 ],
                    "text": "adc~ 15 16",
                    "varname": "voice_adc"
                }
            },
            {
                "box": {
                    "id": "voice-sum",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "signal" ],
                    "patching_rect": [ 820.0, 282.0, 40.0, 22.0 ],
                    "text": "+~"
                }
            },
            {
                "box": {
                    "id": "voice-half",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "signal" ],
                    "patching_rect": [ 820.0, 312.0, 55.0, 22.0 ],
                    "text": "*~ 0.5"
                }
            },
            {
                "box": {
                    "id": "voice-input-meter",
                    "maxclass": "meter~",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 895.0, 312.0, 65.0, 22.0 ]
                }
            },
            {
                "box": {
                    "id": "voice-sigmund",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "float", "float" ],
                    "patching_rect": [ 820.0, 350.0, 130.0, 22.0 ],
                    "text": "sigmund~ pitch env",
                    "varname": "voice_sigmund"
                }
            },
            {
                "box": {
                    "id": "voice-zerox",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "signal", "signal" ],
                    "patching_rect": [ 1145.0, 350.0, 60.0, 22.0 ],
                    "text": "zerox~"
                }
            },
            {
                "box": {
                    "id": "voice-pitch-normalize",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 820.0, 390.0, 311.0, 22.0 ],
                    "text": "expr ($f1 < 0.) * -1. + ($f1 >= 0.) * min(127.\\, max(0.\\, $f1))"
                }
            },
            {
                "box": {
                    "id": "voice-pitch-store",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 820.0, 420.0, 45.0, 22.0 ],
                    "text": "f -1."
                }
            },
            {
                "box": {
                    "id": "voice-env-offset-add",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 975.0, 390.0, 65.0, 22.0 ],
                    "text": "+ -100."
                }
            },
            {
                "box": {
                    "id": "voice-env-offset-load",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 975.0, 420.0, 100.0, 22.0 ],
                    "text": "loadmess -100."
                }
            },
            {
                "box": {
                    "format": 6,
                    "id": "voice-env-offset-number",
                    "maxclass": "flonum",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "bang" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1085.0, 420.0, 60.0, 22.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_invisible": 1,
                            "parameter_longname": "voice_env_offset",
                            "parameter_modmode": 0,
                            "parameter_shortname": "voice_env_offset",
                            "parameter_type": 3
                        }
                    },
                    "varname": "voice_env_offset"
                }
            },
            {
                "box": {
                    "id": "voice-env-offset-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1150.0, 420.0, 190.0, 20.0 ],
                    "text": "Editable env dBFS offset"
                }
            },
            {
                "box": {
                    "id": "voice-loudness-clip",
                    "maxclass": "newobj",
                    "numinlets": 3,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 975.0, 450.0, 95.0, 22.0 ],
                    "text": "clip -120. 6."
                }
            },
            {
                "box": {
                    "id": "voice-loudness-store",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 975.0, 480.0, 55.0, 22.0 ],
                    "text": "f -120."
                }
            },
            {
                "box": {
                    "id": "voice-env-dbfs-store",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 1085.0, 480.0, 55.0, 22.0 ],
                    "text": "f -120."
                }
            },
            {
                "box": {
                    "format": 6,
                    "id": "voice-env-dbfs-display",
                    "maxclass": "flonum",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "bang" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1085.0, 510.0, 60.0, 22.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_invisible": 1,
                            "parameter_longname": "voice_env_dbfs_display",
                            "parameter_modmode": 0,
                            "parameter_shortname": "voice_env_dbfs_display",
                            "parameter_type": 3
                        }
                    },
                    "varname": "voice_env_dbfs_display"
                }
            },
            {
                "box": {
                    "id": "voice-env-dbfs-display-load",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1150.0, 540.0, 105.0, 22.0 ],
                    "text": "loadmess -120."
                }
            },
            {
                "box": {
                    "id": "voice-env-dbfs-display-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1150.0, 510.0, 190.0, 20.0 ],
                    "text": "dBFS (display only)"
                }
            },
            {
                "box": {
                    "id": "voice-onset-frame-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "float", "bang" ],
                    "patching_rect": [ 975.0, 525.0, 55.0, 22.0 ],
                    "text": "t f b"
                }
            },
            {
                "box": {
                    "id": "voice-onset-floor",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 975.0, 555.0, 45.0, 22.0 ],
                    "text": "f -120."
                }
            },
            {
                "box": {
                    "format": 6,
                    "id": "voice-onset-threshold-number",
                    "maxclass": "flonum",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "bang" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1080.0, 525.0, 60.0, 22.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_invisible": 1,
                            "parameter_longname": "voice_onset_rise_db",
                            "parameter_modmode": 0,
                            "parameter_shortname": "voice_onset_rise_db",
                            "parameter_type": 3
                        }
                    },
                    "varname": "voice_onset_rise_db"
                }
            },
            {
                "box": {
                    "id": "voice-onset-threshold-load",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1080.0, 555.0, 90.0, 22.0 ],
                    "text": "loadmess 6."
                }
            },
            {
                "box": {
                    "id": "voice-onset-threshold-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1145.0, 525.0, 210.0, 20.0 ],
                    "text": "Editable rise dB (default 6)"
                }
            },
            {
                "box": {
                    "id": "voice-onset-env-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "float", "float" ],
                    "patching_rect": [ 975.0, 585.0, 50.0, 22.0 ],
                    "text": "t f f"
                }
            },
            {
                "box": {
                    "id": "voice-onset-current",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 975.0, 615.0, 55.0, 22.0 ],
                    "text": "f -120."
                }
            },
            {
                "box": {
                    "id": "voice-onset-detect-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "float", "bang" ],
                    "patching_rect": [ 1045.0, 585.0, 50.0, 22.0 ],
                    "text": "t f b"
                }
            },
            {
                "box": {
                    "id": "voice-onset-detect-inputs",
                    "maxclass": "newobj",
                    "numinlets": 3,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1045.0, 615.0, 100.0, 22.0 ],
                    "text": "pack f f f"
                }
            },
            {
                "box": {
                    "id": "voice-onset-rise-test",
                    "maxclass": "newobj",
                    "numinlets": 3,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1045.0, 645.0, 180.0, 22.0 ],
                    "text": "expr ($f1 - $f2) > $f3"
                }
            },
            {
                "box": {
                    "id": "voice-onset-floor-inputs",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1265.0, 585.0, 75.0, 22.0 ],
                    "text": "pack f f"
                }
            },
            {
                "box": {
                    "id": "voice-onset-floor-next",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1265.0, 615.0, 180.0, 22.0 ],
                    "text": "expr min($f1\\, $f2 + 1.)"
                }
            },
            {
                "box": {
                    "id": "voice-onset-floor-label",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1465.0, 615.0, 430.0, 33.0 ],
                    "text": "Floor follows falls immediately and rises 1 dB per 125 ms frame; onset resets it to the current envelope."
                }
            },
            {
                "box": {
                    "id": "voice-onset-select",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 2,
                    "outlettype": [ "bang", "" ],
                    "patching_rect": [ 1045.0, 675.0, 50.0, 22.0 ],
                    "text": "sel 1"
                }
            },
            {
                "box": {
                    "id": "voice-onset-one",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1045.0, 705.0, 35.0, 22.0 ],
                    "text": "1"
                }
            },
            {
                "box": {
                    "id": "voice-onset-hold",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1045.0, 735.0, 80.0, 22.0 ],
                    "text": "speedlim 80"
                }
            },
            {
                "box": {
                    "id": "voice-onset-latch",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "int" ],
                    "patching_rect": [ 1045.0, 765.0, 45.0, 22.0 ],
                    "text": "i 0",
                    "varname": "voice_onset_latch"
                }
            },
            {
                "box": {
                    "id": "voice-crossings-average",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "signal" ],
                    "patching_rect": [ 1145.0, 390.0, 120.0, 22.0 ],
                    "text": "average~ 192000",
                    "varname": "voice_crossings_frame_average"
                }
            },
            {
                "box": {
                    "id": "voice-snapshot",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 1145.0, 420.0, 75.0, 22.0 ],
                    "text": "snapshot~"
                }
            },
            {
                "box": {
                    "id": "voice-brightness-inputs",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1145.0, 450.0, 75.0, 22.0 ],
                    "text": "pak f f"
                }
            },
            {
                "box": {
                    "id": "voice-brightness-rate",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1145.0, 480.0, 180.0, 22.0 ],
                    "text": "expr $f1 * $f2 / 2."
                }
            },
            {
                "box": {
                    "id": "voice-brightness-clip",
                    "maxclass": "newobj",
                    "numinlets": 3,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1145.0, 510.0, 100.0, 22.0 ],
                    "text": "clip 0. 24000."
                }
            },
            {
                "box": {
                    "id": "voice-brightness-window-samples",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1580.0, 390.0, 150.0, 22.0 ],
                    "text": "expr int($f1 * 0.125)"
                }
            },
            {
                "box": {
                    "id": "voice-brightness-accumulation-label",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1580.0, 450.0, 520.0, 33.0 ],
                    "text": "zerox~ right outlet emits positive unit impulses; average~'s default bipolar mode averages crossings over 0.125 × sample-rate samples. Frequency = mean/sample × sample rate / 2."
                }
            },
            {
                "box": {
                    "id": "voice-metro",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "bang" ],
                    "patching_rect": [ 1320.0, 950.0, 80.0, 22.0 ],
                    "text": "metro 125",
                    "varname": "voice_metro"
                }
            },
            {
                "box": {
                    "id": "voice-sample-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 5,
                    "outlettype": [ "bang", "bang", "bang", "bang", "bang" ],
                    "patching_rect": [ 1320.0, 980.0, 100.0, 22.0 ],
                    "text": "t b b b b b"
                }
            },
            {
                "box": {
                    "id": "voice-pitch-env-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "bang", "bang" ],
                    "patching_rect": [ 1320.0, 1010.0, 50.0, 22.0 ],
                    "text": "t b b"
                }
            },
            {
                "box": {
                    "id": "voice-counter",
                    "maxclass": "newobj",
                    "numinlets": 5,
                    "numoutlets": 4,
                    "outlettype": [ "int", "", "", "int" ],
                    "patching_rect": [ 1320.0, 1040.0, 150.0, 22.0 ],
                    "text": "counter 1 2147483647",
                    "varname": "voice_sequence"
                }
            },
            {
                "box": {
                    "id": "voice-source-constant",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1480.0, 1040.0, 95.0, 22.0 ],
                    "text": "loadmess 1"
                }
            },
            {
                "box": {
                    "id": "voice-feature-pack",
                    "maxclass": "newobj",
                    "numinlets": 7,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1320.0, 1070.0, 165.0, 22.0 ],
                    "text": "pack i i f f i f f",
                    "varname": "voice_feature_pack"
                }
            },
            {
                "box": {
                    "id": "voice-send-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "bang", "" ],
                    "patching_rect": [ 1320.0, 1100.0, 45.0, 22.0 ],
                    "text": "t b l"
                }
            },
            {
                "box": {
                    "id": "voice-prepend",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1320.0, 1130.0, 190.0, 22.0 ],
                    "text": "prepend /euterpe/features",
                    "varname": "voice_osc_prepend"
                }
            },
            {
                "box": {
                    "id": "voice-monitor-gate",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1320.0, 1160.0, 55.0, 22.0 ],
                    "text": "gate 1"
                }
            },
            {
                "box": {
                    "id": "voice-monitor-close-on-load",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1540.0, 1160.0, 85.0, 22.0 ],
                    "text": "loadmess 0"
                }
            },
            {
                "box": {
                    "id": "voice-onset-reset",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1540.0, 1100.0, 35.0, 22.0 ],
                    "text": "0"
                }
            },
            {
                "box": {
                    "id": "voice-onset-read-reset-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "bang", "bang" ],
                    "patching_rect": [ 1590.0, 1100.0, 50.0, 22.0 ],
                    "text": "t b b"
                }
            },
            {
                "box": {
                    "id": "voice-salience-pair",
                    "maxclass": "newobj",
                    "numinlets": 4,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 975.0, 875.0, 110.0, 22.0 ],
                    "text": "pack f f f f"
                }
            },
            {
                "box": {
                    "format": 6,
                    "id": "voice-salience-gate-number",
                    "maxclass": "flonum",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "bang" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1300.0, 875.0, 60.0, 22.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_invisible": 1,
                            "parameter_longname": "voice_salience_gate_dbfs",
                            "parameter_modmode": 0,
                            "parameter_shortname": "voice_salience_gate_dbfs",
                            "parameter_type": 3
                        }
                    },
                    "varname": "voice_salience_gate_dbfs"
                }
            },
            {
                "box": {
                    "id": "voice-salience-gate-load",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1300.0, 905.0, 100.0, 22.0 ],
                    "text": "loadmess -60."
                }
            },
            {
                "box": {
                    "id": "voice-salience-gate-label",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1365.0, 875.0, 300.0, 20.0 ],
                    "text": "Editable salience floor (default -60 dBFS)"
                }
            },
            {
                "box": {
                    "id": "voice-pitch-stability-order",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "float", "float" ],
                    "patching_rect": [ 975.0, 805.0, 90.0, 22.0 ],
                    "text": "t f f"
                }
            },
            {
                "box": {
                    "id": "voice-pitch-change",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "int" ],
                    "patching_rect": [ 975.0, 905.0, 45.0, 22.0 ],
                    "text": "-"
                }
            },
            {
                "box": {
                    "id": "voice-pitch-change-initial",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1030.0, 905.0, 95.0, 22.0 ],
                    "text": "loadmess -1."
                }
            },
            {
                "box": {
                    "id": "voice-salience",
                    "maxclass": "newobj",
                    "numinlets": 4,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 975.0, 935.0, 430.0, 22.0 ],
                    "text": "expr ($f1 >= 0. && $f2 >= $f3) * max(0.\\, 1. - (abs($f4) / 0.5))"
                }
            },
            {
                "box": {
                    "id": "udp-sender",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 700.0, 1285.0, 190.0, 22.0 ],
                    "text": "udpsend 127.0.0.1 9001",
                    "varname": "shared_loopback_udp_sender"
                }
            },
            {
                "box": {
                    "id": "osc-print",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 700.0, 1320.0, 190.0, 22.0 ],
                    "text": "print euterpe-features"
                }
            },
            {
                "box": {
                    "id": "osc-contract-note",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 1370.0, 922.0, 33.0 ],
                    "text": "Each source emits /euterpe/features with seq, source, loudness dB, brightness Hz, onset 0/1, pitch MIDI (-1 unpitched), salience 0–1. 125 ms/source = 16 datagrams/s total."
                }
            },
            {
                "box": {
                    "id": "analysis-method-note",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 1410.0, 1188.0, 33.0 ],
                    "text": "Loudness = sigmund~ env Pd dB plus editable per-source offset (default −100) to dBFS, clipped −120..6. Salience is pitch stability: 1 at ≤0 semitone change, tapering to 0 at 0.5; zero if unpitched or below editable -60 dBFS."
                }
            },
            {
                "box": {
                    "id": "brightness-onset-note",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 1450.0, 1746.0, 33.0 ],
                    "text": "zerox~ right outlet emits positive unit impulses; average~ defaults to bipolar mean over 0.125 × sample-rate samples. Brightness = mean crossings/sample × sample rate / 2, clipped 0..24000 Hz. Onset compares dBFS to a short-term floor on every envelope event, editable +6 dB default, speedlim 80 ms, then a per-frame latch."
                }
            },
            {
                "box": {
                    "id": "sigmund-env-calibration-note",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 1490.0, 820.0, 33.0 ],
                    "text": "sigmund~ env is Pd dB (100 = full scale); owner: confirm silence reads ≈ -100 dBFS and a loud signal ≈ -10..0; adjust offset if your sigmund~ build differs."
                }
            }
        ],
        "lines": [
            {
                "patchline": {
                    "destination": [ "dspstate", 0 ],
                    "source": [ "dsp-refresh-button", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-brightness-inputs", 1 ],
                    "order": 3,
                    "source": [ "dspstate", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-brightness-window-samples", 0 ],
                    "order": 2,
                    "source": [ "dspstate", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-brightness-inputs", 1 ],
                    "order": 1,
                    "source": [ "dspstate", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-brightness-window-samples", 0 ],
                    "order": 0,
                    "source": [ "dspstate", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "meso-status-outlet", 0 ],
                    "order": 1,
                    "source": [ "iac-subpatch", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "st-unpack", 0 ],
                    "order": 0,
                    "source": [ "iac-subpatch", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-channel-1-meter", 0 ],
                    "order": 0,
                    "source": [ "lottery-adc", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-channel-2-meter", 0 ],
                    "order": 0,
                    "source": [ "lottery-adc", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-selector", 2 ],
                    "order": 1,
                    "source": [ "lottery-adc", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-selector", 1 ],
                    "order": 1,
                    "source": [ "lottery-adc", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-sum", 1 ],
                    "order": 2,
                    "source": [ "lottery-adc", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-sum", 0 ],
                    "order": 2,
                    "source": [ "lottery-adc", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "iac-subpatch", 1 ],
                    "order": 0,
                    "source": [ "lottery-brightness-clip", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-feature-pack", 3 ],
                    "order": 1,
                    "source": [ "lottery-brightness-clip", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-brightness-rate", 0 ],
                    "source": [ "lottery-brightness-inputs", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-brightness-clip", 0 ],
                    "source": [ "lottery-brightness-rate", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-crossings-average", 0 ],
                    "source": [ "lottery-brightness-window-samples", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-feature-pack", 0 ],
                    "source": [ "lottery-counter", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-snapshot", 0 ],
                    "source": [ "lottery-crossings-average", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-density-clock-order", 0 ],
                    "source": [ "lottery-density-clock", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-density-reset", 0 ],
                    "source": [ "lottery-density-clock-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-density-value", 0 ],
                    "source": [ "lottery-density-clock-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-density-clock", 0 ],
                    "source": [ "lottery-density-clock-start", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-density-value", 1 ],
                    "source": [ "lottery-density-counter", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-density-counter", 2 ],
                    "order": 1,
                    "source": [ "lottery-density-reset", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-density-value", 1 ],
                    "order": 0,
                    "source": [ "lottery-density-reset", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "iac-subpatch", 2 ],
                    "source": [ "lottery-density-value", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-env-dbfs-display", 0 ],
                    "source": [ "lottery-env-dbfs-display-load", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-env-dbfs-display", 0 ],
                    "order": 0,
                    "source": [ "lottery-env-dbfs-store", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-frame-order", 0 ],
                    "order": 2,
                    "source": [ "lottery-env-dbfs-store", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-salience-pair", 1 ],
                    "order": 1,
                    "source": [ "lottery-env-dbfs-store", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-env-dbfs-store", 1 ],
                    "order": 0,
                    "source": [ "lottery-env-offset-add", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-loudness-clip", 0 ],
                    "order": 2,
                    "source": [ "lottery-env-offset-add", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-env-order", 0 ],
                    "order": 1,
                    "source": [ "lottery-env-offset-add", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-env-offset-number", 0 ],
                    "source": [ "lottery-env-offset-load", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-env-offset-add", 1 ],
                    "source": [ "lottery-env-offset-number", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-send-order", 0 ],
                    "source": [ "lottery-feature-pack", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-selector", 3 ],
                    "source": [ "lottery-half", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-loudness-store", 1 ],
                    "source": [ "lottery-loudness-clip", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "iac-subpatch", 0 ],
                    "order": 0,
                    "source": [ "lottery-loudness-store", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-feature-pack", 2 ],
                    "order": 1,
                    "source": [ "lottery-loudness-store", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-sample-order", 0 ],
                    "source": [ "lottery-metro", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-monitor-gate", 0 ],
                    "source": [ "lottery-monitor-close-on-load", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "osc-print", 0 ],
                    "source": [ "lottery-monitor-gate", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-floor", 1 ],
                    "source": [ "lottery-onset-current", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-rise-test", 0 ],
                    "source": [ "lottery-onset-detect-inputs", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-detect-inputs", 0 ],
                    "source": [ "lottery-onset-detect-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-floor", 0 ],
                    "source": [ "lottery-onset-detect-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-current", 1 ],
                    "source": [ "lottery-onset-env-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-detect-order", 0 ],
                    "source": [ "lottery-onset-env-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-detect-inputs", 1 ],
                    "order": 1,
                    "source": [ "lottery-onset-floor", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-floor-inputs", 1 ],
                    "order": 0,
                    "source": [ "lottery-onset-floor", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-floor-next", 0 ],
                    "source": [ "lottery-onset-floor-inputs", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-floor", 1 ],
                    "source": [ "lottery-onset-floor-next", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-floor", 0 ],
                    "source": [ "lottery-onset-frame-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-floor-inputs", 0 ],
                    "source": [ "lottery-onset-frame-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-latch", 1 ],
                    "source": [ "lottery-onset-hold", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "iac-subpatch", 3 ],
                    "order": 0,
                    "source": [ "lottery-onset-latch", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-feature-pack", 4 ],
                    "order": 1,
                    "source": [ "lottery-onset-latch", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-hold", 0 ],
                    "source": [ "lottery-onset-one", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-latch", 0 ],
                    "source": [ "lottery-onset-read-reset-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-reset", 0 ],
                    "source": [ "lottery-onset-read-reset-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-latch", 1 ],
                    "source": [ "lottery-onset-reset", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-select", 0 ],
                    "source": [ "lottery-onset-rise-test", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-density-counter", 0 ],
                    "order": 0,
                    "source": [ "lottery-onset-select", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-current", 0 ],
                    "order": 2,
                    "source": [ "lottery-onset-select", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-one", 0 ],
                    "order": 1,
                    "source": [ "lottery-onset-select", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-threshold-number", 0 ],
                    "source": [ "lottery-onset-threshold-load", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-detect-inputs", 2 ],
                    "source": [ "lottery-onset-threshold-number", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-salience-pair", 3 ],
                    "source": [ "lottery-pitch-change", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-pitch-change", 1 ],
                    "source": [ "lottery-pitch-change-initial", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-env-dbfs-store", 0 ],
                    "source": [ "lottery-pitch-env-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-pitch-store", 0 ],
                    "source": [ "lottery-pitch-env-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-pitch-store", 1 ],
                    "source": [ "lottery-pitch-normalize", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-pitch-change", 0 ],
                    "source": [ "lottery-pitch-stability-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-pitch-change", 1 ],
                    "order": 0,
                    "source": [ "lottery-pitch-stability-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-salience-pair", 0 ],
                    "order": 1,
                    "source": [ "lottery-pitch-stability-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-feature-pack", 5 ],
                    "order": 0,
                    "source": [ "lottery-pitch-store", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-pitch-stability-order", 0 ],
                    "order": 1,
                    "source": [ "lottery-pitch-store", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-monitor-gate", 1 ],
                    "order": 1,
                    "source": [ "lottery-prepend", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "udp-sender", 0 ],
                    "order": 0,
                    "source": [ "lottery-prepend", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "iac-subpatch", 4 ],
                    "order": 0,
                    "source": [ "lottery-salience", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-feature-pack", 6 ],
                    "order": 1,
                    "source": [ "lottery-salience", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-salience-gate-number", 0 ],
                    "source": [ "lottery-salience-gate-load", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-salience-pair", 2 ],
                    "source": [ "lottery-salience-gate-number", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-salience", 0 ],
                    "source": [ "lottery-salience-pair", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-counter", 0 ],
                    "source": [ "lottery-sample-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-loudness-store", 0 ],
                    "source": [ "lottery-sample-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-onset-read-reset-order", 0 ],
                    "source": [ "lottery-sample-order", 4 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-pitch-env-order", 0 ],
                    "source": [ "lottery-sample-order", 3 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-snapshot", 1 ],
                    "source": [ "lottery-sample-order", 2 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-selector", 0 ],
                    "source": [ "lottery-select-1", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-selector", 0 ],
                    "source": [ "lottery-select-2", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-selector", 0 ],
                    "source": [ "lottery-select-3", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-selected-meter", 0 ],
                    "order": 1,
                    "source": [ "lottery-selector", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-sigmund", 0 ],
                    "order": 2,
                    "source": [ "lottery-selector", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-zerox", 0 ],
                    "order": 0,
                    "source": [ "lottery-selector", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-prepend", 0 ],
                    "source": [ "lottery-send-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-env-offset-add", 0 ],
                    "source": [ "lottery-sigmund", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-pitch-normalize", 0 ],
                    "source": [ "lottery-sigmund", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-brightness-inputs", 0 ],
                    "source": [ "lottery-snapshot", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-feature-pack", 1 ],
                    "source": [ "lottery-source-constant", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-half", 0 ],
                    "source": [ "lottery-sum", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-crossings-average", 0 ],
                    "source": [ "lottery-zerox", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-metro", 0 ],
                    "order": 1,
                    "source": [ "master-toggle", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-metro", 0 ],
                    "order": 0,
                    "source": [ "master-toggle", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-12", 0 ],
                    "source": [ "master-toggle-on-load", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-17", 5 ],
                    "source": [ "mira-pad-capture-one", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-17", 2 ],
                    "source": [ "mira-pad-denser-one", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-17", 8 ],
                    "source": [ "mira-pad-end-one", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-17", 1 ],
                    "source": [ "mira-pad-next-one", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-17", 0 ],
                    "source": [ "mira-pad-prev-one", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-17", 3 ],
                    "source": [ "mira-pad-sparser-one", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-17", 4 ],
                    "source": [ "mira-pad-speak-one", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "lottery-monitor-gate", 0 ],
                    "order": 1,
                    "source": [ "monitor-toggle", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-monitor-gate", 0 ],
                    "order": 0,
                    "source": [ "monitor-toggle", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-2", 0 ],
                    "source": [ "obj-1", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-3", 0 ],
                    "source": [ "obj-1", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-1", 0 ],
                    "source": [ "obj-12", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "mira-pad-prev-one", 0 ],
                    "source": [ "obj-18", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "dsp-stop", 0 ],
                    "source": [ "obj-2", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "iac-subpatch", 5 ],
                    "source": [ "obj-2", 2 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "master-toggle", 0 ],
                    "order": 1,
                    "source": [ "obj-2", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "monitor-toggle", 0 ],
                    "order": 0,
                    "source": [ "obj-2", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "mira-pad-next-one", 0 ],
                    "source": [ "obj-20", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "mira-pad-sparser-one", 0 ],
                    "source": [ "obj-21", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "mira-pad-denser-one", 0 ],
                    "source": [ "obj-22", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-17", 7 ],
                    "source": [ "obj-23", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "mira-pad-speak-one", 0 ],
                    "source": [ "obj-24", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "mira-pad-capture-one", 0 ],
                    "source": [ "obj-28", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "dsp-start", 0 ],
                    "source": [ "obj-3", 2 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "iac-subpatch", 5 ],
                    "source": [ "obj-3", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "master-toggle", 0 ],
                    "order": 1,
                    "source": [ "obj-3", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "monitor-toggle", 0 ],
                    "order": 0,
                    "source": [ "obj-3", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "mira-pad-end-one", 0 ],
                    "source": [ "obj-30", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-17", 6 ],
                    "source": [ "obj-33", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-9", 0 ],
                    "source": [ "obj-5", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-8", 0 ],
                    "source": [ "obj-9", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "st-pitch", 0 ],
                    "source": [ "st-pc-dash", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "st-pc-dash", 0 ],
                    "source": [ "st-pc-none", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "st-pitch", 0 ],
                    "source": [ "st-pc-none", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "st-ending", 0 ],
                    "source": [ "st-unpack", 4 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "st-frozen", 0 ],
                    "source": [ "st-unpack", 2 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "st-index", 0 ],
                    "source": [ "st-unpack", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "st-macrostale", 0 ],
                    "source": [ "st-unpack", 5 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "st-pc-none", 0 ],
                    "source": [ "st-unpack", 8 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "st-region", 0 ],
                    "source": [ "st-unpack", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "st-runaway", 0 ],
                    "source": [ "st-unpack", 6 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "st-selfecho", 0 ],
                    "source": [ "st-unpack", 7 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "st-silenced", 0 ],
                    "source": [ "st-unpack", 3 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-sum", 1 ],
                    "source": [ "voice-adc", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-sum", 0 ],
                    "source": [ "voice-adc", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-feature-pack", 3 ],
                    "source": [ "voice-brightness-clip", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-brightness-rate", 0 ],
                    "source": [ "voice-brightness-inputs", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-brightness-clip", 0 ],
                    "source": [ "voice-brightness-rate", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-crossings-average", 0 ],
                    "source": [ "voice-brightness-window-samples", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-feature-pack", 0 ],
                    "source": [ "voice-counter", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-snapshot", 0 ],
                    "source": [ "voice-crossings-average", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-env-dbfs-display", 0 ],
                    "source": [ "voice-env-dbfs-display-load", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-env-dbfs-display", 0 ],
                    "order": 0,
                    "source": [ "voice-env-dbfs-store", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-frame-order", 0 ],
                    "order": 2,
                    "source": [ "voice-env-dbfs-store", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-salience-pair", 1 ],
                    "order": 1,
                    "source": [ "voice-env-dbfs-store", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-env-dbfs-store", 1 ],
                    "order": 0,
                    "source": [ "voice-env-offset-add", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-loudness-clip", 0 ],
                    "order": 2,
                    "source": [ "voice-env-offset-add", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-env-order", 0 ],
                    "order": 1,
                    "source": [ "voice-env-offset-add", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-env-offset-number", 0 ],
                    "source": [ "voice-env-offset-load", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-env-offset-add", 1 ],
                    "source": [ "voice-env-offset-number", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-send-order", 0 ],
                    "source": [ "voice-feature-pack", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-input-meter", 0 ],
                    "order": 1,
                    "source": [ "voice-half", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-sigmund", 0 ],
                    "order": 2,
                    "source": [ "voice-half", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-zerox", 0 ],
                    "order": 0,
                    "source": [ "voice-half", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-loudness-store", 1 ],
                    "source": [ "voice-loudness-clip", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-feature-pack", 2 ],
                    "source": [ "voice-loudness-store", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-sample-order", 0 ],
                    "source": [ "voice-metro", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-monitor-gate", 0 ],
                    "source": [ "voice-monitor-close-on-load", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "osc-print", 0 ],
                    "source": [ "voice-monitor-gate", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-floor", 1 ],
                    "source": [ "voice-onset-current", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-rise-test", 0 ],
                    "source": [ "voice-onset-detect-inputs", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-detect-inputs", 0 ],
                    "source": [ "voice-onset-detect-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-floor", 0 ],
                    "source": [ "voice-onset-detect-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-current", 1 ],
                    "source": [ "voice-onset-env-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-detect-order", 0 ],
                    "source": [ "voice-onset-env-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-detect-inputs", 1 ],
                    "order": 1,
                    "source": [ "voice-onset-floor", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-floor-inputs", 1 ],
                    "order": 0,
                    "source": [ "voice-onset-floor", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-floor-next", 0 ],
                    "source": [ "voice-onset-floor-inputs", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-floor", 1 ],
                    "source": [ "voice-onset-floor-next", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-floor", 0 ],
                    "source": [ "voice-onset-frame-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-floor-inputs", 0 ],
                    "source": [ "voice-onset-frame-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-latch", 1 ],
                    "source": [ "voice-onset-hold", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-feature-pack", 4 ],
                    "source": [ "voice-onset-latch", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-hold", 0 ],
                    "source": [ "voice-onset-one", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-latch", 0 ],
                    "source": [ "voice-onset-read-reset-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-reset", 0 ],
                    "source": [ "voice-onset-read-reset-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-latch", 1 ],
                    "source": [ "voice-onset-reset", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-select", 0 ],
                    "source": [ "voice-onset-rise-test", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-current", 0 ],
                    "order": 1,
                    "source": [ "voice-onset-select", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-one", 0 ],
                    "order": 0,
                    "source": [ "voice-onset-select", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-threshold-number", 0 ],
                    "source": [ "voice-onset-threshold-load", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-detect-inputs", 2 ],
                    "source": [ "voice-onset-threshold-number", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-salience-pair", 3 ],
                    "source": [ "voice-pitch-change", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-pitch-change", 1 ],
                    "source": [ "voice-pitch-change-initial", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-env-dbfs-store", 0 ],
                    "source": [ "voice-pitch-env-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-pitch-store", 0 ],
                    "source": [ "voice-pitch-env-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-pitch-store", 1 ],
                    "source": [ "voice-pitch-normalize", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-pitch-change", 0 ],
                    "source": [ "voice-pitch-stability-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-pitch-change", 1 ],
                    "order": 0,
                    "source": [ "voice-pitch-stability-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-salience-pair", 0 ],
                    "order": 1,
                    "source": [ "voice-pitch-stability-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-feature-pack", 5 ],
                    "order": 0,
                    "source": [ "voice-pitch-store", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-pitch-stability-order", 0 ],
                    "order": 1,
                    "source": [ "voice-pitch-store", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "udp-sender", 0 ],
                    "order": 1,
                    "source": [ "voice-prepend", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-monitor-gate", 1 ],
                    "order": 0,
                    "source": [ "voice-prepend", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-feature-pack", 6 ],
                    "source": [ "voice-salience", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-salience-gate-number", 0 ],
                    "source": [ "voice-salience-gate-load", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-salience-pair", 2 ],
                    "source": [ "voice-salience-gate-number", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-salience", 0 ],
                    "source": [ "voice-salience-pair", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-counter", 0 ],
                    "source": [ "voice-sample-order", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-loudness-store", 0 ],
                    "source": [ "voice-sample-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-onset-read-reset-order", 0 ],
                    "source": [ "voice-sample-order", 4 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-pitch-env-order", 0 ],
                    "source": [ "voice-sample-order", 3 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-snapshot", 1 ],
                    "source": [ "voice-sample-order", 2 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-prepend", 0 ],
                    "source": [ "voice-send-order", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-env-offset-add", 0 ],
                    "source": [ "voice-sigmund", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-pitch-normalize", 0 ],
                    "source": [ "voice-sigmund", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-brightness-inputs", 0 ],
                    "source": [ "voice-snapshot", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-feature-pack", 1 ],
                    "source": [ "voice-source-constant", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-half", 0 ],
                    "source": [ "voice-sum", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "voice-crossings-average", 0 ],
                    "source": [ "voice-zerox", 1 ]
                }
            }
        ],
        "parameters": {
            "dsp-refresh-button": [ "refresh_dsp_values", "refresh_dsp_values", 0 ],
            "lottery-env-dbfs-display": [ "lottery_env_dbfs_display", "lottery_env_dbfs_display", 0 ],
            "lottery-env-offset-number": [ "lottery_env_offset", "lottery_env_offset", 0 ],
            "lottery-onset-threshold-number": [ "lottery_onset_rise_db", "lottery_onset_rise_db", 0 ],
            "lottery-salience-gate-number": [ "lottery_salience_gate_dbfs", "lottery_salience_gate_dbfs", 0 ],
            "master-toggle": [ "master_send_toggle", "master_send_toggle", 0 ],
            "monitor-toggle": [ "print_monitor_toggle", "print_monitor_toggle", 0 ],
            "obj-12": [ "live.toggle", "live.toggle", 0 ],
            "obj-18": [ "live.text", "live.text", 0 ],
            "obj-20": [ "live.text[1]", "live.text", 0 ],
            "obj-21": [ "live.text[2]", "live.text", 0 ],
            "obj-22": [ "live.text[3]", "live.text", 0 ],
            "obj-23": [ "live.toggle[1]", "live.toggle", 0 ],
            "obj-24": [ "live.button", "live.button", 0 ],
            "obj-28": [ "live.button[1]", "live.button", 0 ],
            "obj-30": [ "live.button[2]", "live.button", 0 ],
            "obj-33": [ "live.toggle[2]", "live.toggle", 0 ],
            "st-ending": [ "eu-led-ending", "ending", 0 ],
            "st-frozen": [ "eu-led-frozen", "frozen", 0 ],
            "st-index": [ "eu-dissolution", "dissolution", 0 ],
            "st-macrostale": [ "eu-led-macro-stale", "LLM stale", 0 ],
            "st-pitch": [ "eu-pitch", "pitch", 0 ],
            "st-region": [ "eu-region", "region", 0 ],
            "st-runaway": [ "eu-led-runaway", "runaway", 0 ],
            "st-selfecho": [ "eu-led-self-echo", "self-echo", 0 ],
            "st-silenced": [ "eu-led-silenced", "silenced", 0 ],
            "voice-env-dbfs-display": [ "voice_env_dbfs_display", "voice_env_dbfs_display", 0 ],
            "voice-env-offset-number": [ "voice_env_offset", "voice_env_offset", 0 ],
            "voice-onset-threshold-number": [ "voice_onset_rise_db", "voice_onset_rise_db", 0 ],
            "voice-salience-gate-number": [ "voice_salience_gate_dbfs", "voice_salience_gate_dbfs", 0 ],
            "parameterbanks": {
                "0": {
                    "index": 0,
                    "name": "",
                    "parameters": [ "-", "-", "-", "-", "-", "-", "-", "-" ],
                    "buttons": [ "-", "-", "-", "-", "-", "-", "-", "-" ]
                }
            },
            "inherited_shortname": 1
        },
        "autosave": 0
    }
}