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
  "rect": [
   80,
   80,
   1950,
   1800
  ],
  "boxes": [
   {
    "box": {
     "id": "title",
     "maxclass": "comment",
     "patching_rect": [
      20,
      10,
      1380,
      24
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "EUTERPE LISTEN — local analysis and bounded Lottery In pre-roll capture; no audio output"
    }
   },
   {
    "box": {
     "id": "aggregate-channel-plan",
     "maxclass": "comment",
     "patching_rect": [
      20,
      40,
      1420,
      24
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Max input device: “Local aggregate device” aggregate, 48 kHz; aggregate inputs 1–12 = Model 12, 13–28 = BlackHole 1–16."
    }
   },
   {
    "box": {
     "id": "mic-channel-plan",
     "maxclass": "comment",
     "patching_rect": [
      20,
      66,
      1460,
      24
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Lottery In: adc~ 1 2 = aggregate inputs 1/2, Model 12 Ext. In 1/2. Select ch 1, ch 2, or sum/2; default is phase-safe average (OWNER TO CONFIRM)."
    }
   },
   {
    "box": {
     "id": "voice-channel-plan",
     "maxclass": "comment",
     "patching_rect": [
      20,
      92,
      1460,
      24
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Output tap (analysis only): Live Program Bus → Ext. Out 13/14 → BlackHole 3–4 = aggregate inputs 15–16; never a Live input (OWNER CHECK)"
    }
   },
   {
    "box": {
     "id": "channel-reservations",
     "maxclass": "comment",
     "patching_rect": [
      20,
      118,
      1480,
      24
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "BlackHole 1–2 are reserved for say→sox; do not analyze them. Local capture writes only under ../tmp/dissolution/fragments. Leave owner Max uses on BlackHole ≥5 untouched. No route is live-verified."
    }
   },
   {
    "box": {
     "id": "obj-12",
     "maxclass": "live.toggle",
     "patching_rect": [
      872,
      37,
      29,
      26
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "activebgoncolor": [
      0.0,
      0.8549019607843137,
      0.2823529411764706,
      1.0
     ],
     "parameter_enable": 1,
     "presentation": 1,
     "presentation_rect": [
      152.5,
      168.5,
      49.0,
      48.0
     ],
     "saved_attribute_attributes": {
      "activebgoncolor": {
       "expression": "themecolor.live_macro_assignment"
      },
      "valueof": {
       "parameter_enum": [
        "off",
        "on"
       ],
       "parameter_initial": [
        0.0
       ],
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
     "activebgoncolor": [
      0.0,
      0.8549019607843137,
      0.2823529411764706,
      1.0
     ],
     "annotation": "Freeze",
     "hint": "Freeze",
     "id": "obj-23",
     "maxclass": "live.toggle",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "parameter_enable": 1,
     "patching_rect": [
      1372.0,
      32.5,
      29.0,
      26.0
     ],
     "presentation": 1,
     "presentation_rect": [
      246.0,
      169.0,
      45.5,
      47.0
     ],
     "saved_attribute_attributes": {
      "activebgoncolor": {
       "expression": "themecolor.live_macro_assignment"
      },
      "valueof": {
       "parameter_enum": [
        "off",
        "on"
       ],
       "parameter_initial": [
        0.0
       ],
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
     "activebgoncolor": [
      0.0,
      0.8549019607843137,
      0.2823529411764706,
      1.0
     ],
     "annotation": "Silence",
     "hint": "Silence",
     "id": "obj-33",
     "maxclass": "live.toggle",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "parameter_enable": 1,
     "patching_rect": [
      1372.0,
      73.0,
      29.0,
      26.0
     ],
     "presentation": 1,
     "presentation_rect": [
      381.0,
      169.0,
      45.5,
      47.0
     ],
     "saved_attribute_attributes": {
      "activebgoncolor": {
       "expression": "themecolor.live_macro_assignment"
      },
      "valueof": {
       "parameter_enum": [
        "off",
        "on"
       ],
       "parameter_initial": [
        0.0
       ],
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
     "inactivelcdcolor": [
      0.0,
      0.8274509803921568,
      0.5529411764705883,
      1.0
     ],
     "lcdcolor": [
      0.0,
      0.8549019607843137,
      0.2823529411764706,
      1.0
     ],
     "maxclass": "live.text",
     "mode": 0,
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "parameter_enable": 1,
     "patching_rect": [
      987.75,
      76.0,
      56.5,
      24.0
     ],
     "presentation": 1,
     "presentation_rect": [
      246.0,
      244.0,
      101.0,
      51.0
     ],
     "saved_attribute_attributes": {
      "inactivelcdcolor": {
       "expression": "themecolor.live_play"
      },
      "lcdcolor": {
       "expression": "themecolor.live_macro_assignment"
      },
      "valueof": {
       "parameter_enum": [
        "val1",
        "val2"
       ],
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
     "lcdcolor": [
      0.0,
      0.8549019607843137,
      0.2823529411764706,
      1.0
     ],
     "maxclass": "live.text",
     "mode": 0,
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "parameter_enable": 1,
     "patching_rect": [
      1047.75,
      76.0,
      56.5,
      24.0
     ],
     "presentation": 1,
     "presentation_rect": [
      353.25,
      244.0,
      101.0,
      51.0
     ],
     "saved_attribute_attributes": {
      "lcdcolor": {
       "expression": "themecolor.live_macro_assignment"
      },
      "valueof": {
       "parameter_enum": [
        "val1",
        "val2"
       ],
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
     "lcdcolor": [
      0.0,
      0.8549019607843137,
      0.2823529411764706,
      1.0
     ],
     "maxclass": "live.text",
     "mode": 0,
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "parameter_enable": 1,
     "patching_rect": [
      1047.75,
      109.0,
      56.5,
      24.0
     ],
     "presentation": 1,
     "presentation_rect": [
      480.0,
      244.0,
      101.0,
      51.0
     ],
     "saved_attribute_attributes": {
      "lcdcolor": {
       "expression": "themecolor.live_macro_assignment"
      },
      "valueof": {
       "parameter_enum": [
        "val1",
        "val2"
       ],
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
     "lcdcolor": [
      0.0,
      0.8549019607843137,
      0.2823529411764706,
      1.0
     ],
     "maxclass": "live.text",
     "mode": 0,
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "parameter_enable": 1,
     "patching_rect": [
      987.75,
      109.0,
      56.5,
      24.0
     ],
     "presentation": 1,
     "presentation_rect": [
      588.0,
      244.0,
      101.0,
      51.0
     ],
     "saved_attribute_attributes": {
      "lcdcolor": {
       "expression": "themecolor.live_macro_assignment"
      },
      "valueof": {
       "parameter_enum": [
        "val1",
        "val2"
       ],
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
     "id": "obj-24",
     "maxclass": "live.button",
     "patching_rect": [
      1162.5,
      29,
      32,
      33
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "activebgoncolor": [
      0.0,
      0.8549019607843137,
      0.2823529411764706,
      1.0
     ],
     "annotation": "Speak",
     "bgcolor": [
      0.0,
      0.8549019607843137,
      0.2823529411764706,
      1.0
     ],
     "hint": "Speak",
     "parameter_enable": 1,
     "presentation": 1,
     "presentation_rect": [
      151.5,
      251,
      51,
      52
     ],
     "saved_attribute_attributes": {
      "activebgoncolor": {
       "expression": "themecolor.live_macro_assignment"
      },
      "bgcolor": {
       "expression": "themecolor.live_macro_assignment"
      },
      "valueof": {
       "parameter_enum": [
        "off",
        "on"
       ],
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
     "activebgoncolor": [
      0.0,
      0.8549019607843137,
      0.2823529411764706,
      1.0
     ],
     "annotation": "Capture",
     "bgcolor": [
      0.0,
      0.8549019607843137,
      0.2823529411764706,
      1.0
     ],
     "hint": "Capture",
     "id": "obj-28",
     "maxclass": "live.button",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "parameter_enable": 1,
     "patching_rect": [
      1162.5,
      69.0,
      32.0,
      33.0
     ],
     "presentation": 1,
     "presentation_rect": [
      151.5,
      316.0,
      51.0,
      52.0
     ],
     "saved_attribute_attributes": {
      "activebgoncolor": {
       "expression": "themecolor.live_macro_assignment"
      },
      "bgcolor": {
       "expression": "themecolor.live_macro_assignment"
      },
      "valueof": {
       "parameter_enum": [
        "off",
        "on"
       ],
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
     "activebgoncolor": [
      0.0,
      0.8549019607843137,
      0.2823529411764706,
      1.0
     ],
     "annotation": "End",
     "bgcolor": [
      0.0,
      0.8549019607843137,
      0.2823529411764706,
      1.0
     ],
     "hint": "End",
     "id": "obj-30",
     "maxclass": "live.button",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "parameter_enable": 1,
     "patching_rect": [
      1162.5,
      109.0,
      32.0,
      33.0
     ],
     "presentation": 1,
     "presentation_rect": [
      151.5,
      388.5,
      51.0,
      52.0
     ],
     "saved_attribute_attributes": {
      "activebgoncolor": {
       "expression": "themecolor.live_macro_assignment"
      },
      "bgcolor": {
       "expression": "themecolor.live_macro_assignment"
      },
      "valueof": {
       "parameter_enum": [
        "off",
        "on"
       ],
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
     "patching_rect": [
      130,
      180,
      150,
      20
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "ON/OFF",
     "presentation": 1,
     "presentation_rect": [
      98,
      185.5,
      56,
      20
     ]
    }
   },
   {
    "box": {
     "id": "obj-16",
     "maxclass": "comment",
     "patching_rect": [
      919.5,
      38,
      213,
      24
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Kleromancy Control",
     "presentation": 1,
     "presentation_rect": [
      144,
      125,
      213,
      24
     ],
     "fontface": 1,
     "fontsize": 16.0
    }
   },
   {
    "box": {
     "id": "obj-6",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      135.0,
      291.0,
      53.0,
      20.0
     ],
     "presentation": 1,
     "presentation_rect": [
      558.0,
      125.0,
      53.0,
      20.0
     ],
     "text": "Chn 1/2"
    }
   },
   {
    "box": {
     "id": "obj-26",
     "maxclass": "comment",
     "patching_rect": [
      1206,
      35.5,
      150,
      20
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "SPEAK",
     "presentation": 1,
     "presentation_rect": [
      105,
      267,
      49,
      20
     ]
    }
   },
   {
    "box": {
     "id": "obj-27",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      1205.5,
      76.0,
      150.0,
      20.0
     ],
     "presentation": 1,
     "presentation_rect": [
      87.5,
      332.0,
      66.0,
      20.0
     ],
     "text": "CAPTURE"
    }
   },
   {
    "box": {
     "id": "obj-29",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      1205.5,
      116.0,
      150.0,
      20.0
     ],
     "presentation": 1,
     "presentation_rect": [
      119.5,
      409.5,
      34.0,
      20.0
     ],
     "text": "END"
    }
   },
   {
    "box": {
     "id": "obj-31",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      1416.0,
      35.5,
      150.0,
      20.0
     ],
     "presentation": 1,
     "presentation_rect": [
      293.0,
      182.0,
      58.0,
      20.0
     ],
     "text": "FREEZE"
    }
   },
   {
    "box": {
     "id": "obj-32",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      1416.0,
      76.0,
      150.0,
      20.0
     ],
     "presentation": 1,
     "presentation_rect": [
      430.0,
      183.0,
      67.0,
      20.0
     ],
     "text": "SILENCE"
    }
   },
   {
    "box": {
     "background": 1,
     "color": [
      0.0,
      0.0,
      0.0,
      1.0
     ],
     "id": "obj-4",
     "ignoreclick": 1,
     "maxclass": "mira.frame",
     "numinlets": 0,
     "numoutlets": 0,
     "patching_rect": [
      1372.0,
      675.0,
      256.00000643730164,
      182.0
     ],
     "presentation": 1,
     "presentation_rect": [
      84.0,
      110.0,
      634.3736423254013,
      451.0
     ]
    }
   },
   {
    "box": {
     "id": "obj-1",
     "maxclass": "newobj",
     "patching_rect": [
      872,
      77,
      44,
      22
     ],
     "numinlets": 3,
     "numoutlets": 3,
     "outlettype": [
      "bang",
      "bang",
      ""
     ],
     "text": "sel 1 0"
    }
   },
   {
    "box": {
     "id": "obj-2",
     "maxclass": "newobj",
     "patching_rect": [
      933,
      120,
      42,
      22
     ],
     "numinlets": 1,
     "numoutlets": 3,
     "outlettype": [
      "int",
      "int",
      "int"
     ],
     "text": "t 0 0 0"
    }
   },
   {
    "box": {
     "id": "obj-3",
     "maxclass": "newobj",
     "patching_rect": [
      863,
      120,
      42,
      22
     ],
     "numinlets": 1,
     "numoutlets": 3,
     "outlettype": [
      "int",
      "int",
      "int"
     ],
     "text": "t 1 1 1"
    }
   },
   {
    "box": {
     "id": "master-toggle-on-load",
     "maxclass": "newobj",
     "patching_rect": [
      980,
      77,
      85,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "loadmess 0"
    }
   },
   {
    "box": {
     "id": "obj-17",
     "maxclass": "newobj",
     "patching_rect": [
      583,
      324,
      186,
      22
     ],
     "numinlets": 9,
     "numoutlets": 0,
     "text": "p mira",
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
      "rect": [
       0,
       0,
       1000,
       780
      ],
      "boxes": [
       {
        "box": {
         "id": "obj-5",
         "maxclass": "inlet",
         "patching_rect": [
          147,
          42,
          30,
          30
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "index": 1,
         "comment": "Prev",
         "annotation": "Prev",
         "hint": "Prev\n"
        }
       },
       {
        "box": {
         "id": "mira-prev-press",
         "maxclass": "newobj",
         "patching_rect": [
          110,
          100,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          ""
         ],
         "text": "sel 1"
        }
       },
       {
        "box": {
         "id": "mira-prev-message",
         "maxclass": "message",
         "patching_rect": [
          110,
          135,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prev"
        }
       },
       {
        "box": {
         "id": "obj-6",
         "maxclass": "inlet",
         "patching_rect": [
          200,
          42,
          30,
          30
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "index": 2,
         "comment": "Next",
         "annotation": "Next",
         "hint": "Next"
        }
       },
       {
        "box": {
         "id": "mira-next-press",
         "maxclass": "newobj",
         "patching_rect": [
          200,
          100,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          ""
         ],
         "text": "sel 1"
        }
       },
       {
        "box": {
         "id": "mira-next-message",
         "maxclass": "message",
         "patching_rect": [
          200,
          135,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "next"
        }
       },
       {
        "box": {
         "id": "obj-7",
         "maxclass": "inlet",
         "patching_rect": [
          247,
          41,
          30,
          30
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "index": 3,
         "comment": "Denser",
         "annotation": "Denser",
         "hint": "Denser"
        }
       },
       {
        "box": {
         "id": "mira-denser-press",
         "maxclass": "newobj",
         "patching_rect": [
          290,
          100,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          ""
         ],
         "text": "sel 1"
        }
       },
       {
        "box": {
         "id": "mira-denser-message",
         "maxclass": "message",
         "patching_rect": [
          290,
          135,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "denser"
        }
       },
       {
        "box": {
         "id": "obj-8",
         "maxclass": "inlet",
         "patching_rect": [
          289,
          38,
          30,
          30
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "index": 4,
         "comment": "Sparser",
         "annotation": "Sparser",
         "hint": "Sparser"
        }
       },
       {
        "box": {
         "id": "mira-sparser-press",
         "maxclass": "newobj",
         "patching_rect": [
          380,
          100,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          ""
         ],
         "text": "sel 1"
        }
       },
       {
        "box": {
         "id": "mira-sparser-message",
         "maxclass": "message",
         "patching_rect": [
          380,
          135,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "sparser"
        }
       },
       {
        "box": {
         "id": "obj-9",
         "maxclass": "inlet",
         "patching_rect": [
          332,
          40,
          30,
          30
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "index": 5,
         "comment": "Speak",
         "annotation": "Speak\n",
         "hint": "Speak"
        }
       },
       {
        "box": {
         "id": "mira-speak-press",
         "maxclass": "newobj",
         "patching_rect": [
          470,
          100,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          ""
         ],
         "text": "sel 1"
        }
       },
       {
        "box": {
         "id": "mira-speak-message",
         "maxclass": "message",
         "patching_rect": [
          470,
          135,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "speak"
        }
       },
       {
        "box": {
         "id": "obj-10",
         "maxclass": "inlet",
         "patching_rect": [
          374,
          40,
          30,
          30
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "index": 6,
         "comment": "Capture",
         "annotation": "Capture\n",
         "hint": "Capture"
        }
       },
       {
        "box": {
         "id": "mira-capture-press",
         "maxclass": "newobj",
         "patching_rect": [
          560,
          100,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          ""
         ],
         "text": "sel 1"
        }
       },
       {
        "box": {
         "id": "mira-capture-message",
         "maxclass": "message",
         "patching_rect": [
          560,
          135,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "capture"
        }
       },
       {
        "box": {
         "id": "obj-12",
         "maxclass": "inlet",
         "patching_rect": [
          431,
          40,
          30,
          30
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "index": 7,
         "comment": "Silence",
         "annotation": "Silence",
         "hint": "Silence"
        }
       },
       {
        "box": {
         "id": "mira-silence-press",
         "maxclass": "newobj",
         "patching_rect": [
          650,
          100,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          ""
         ],
         "text": "sel 1"
        }
       },
       {
        "box": {
         "id": "mira-silence-message",
         "maxclass": "message",
         "patching_rect": [
          650,
          135,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "silence"
        }
       },
       {
        "box": {
         "id": "obj-11",
         "maxclass": "inlet",
         "patching_rect": [
          481,
          40,
          30,
          30
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "index": 8,
         "comment": "Freeze",
         "annotation": "Freeze",
         "hint": "Freeze"
        }
       },
       {
        "box": {
         "id": "mira-freeze-press",
         "maxclass": "newobj",
         "patching_rect": [
          740,
          100,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          ""
         ],
         "text": "sel 1"
        }
       },
       {
        "box": {
         "id": "mira-freeze-message",
         "maxclass": "message",
         "patching_rect": [
          740,
          135,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "freeze"
        }
       },
       {
        "box": {
         "id": "obj-4",
         "maxclass": "inlet",
         "patching_rect": [
          528,
          40,
          30,
          30
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "index": 9,
         "comment": "End",
         "annotation": "End\n",
         "hint": "End"
        }
       },
       {
        "box": {
         "id": "mira-end-press",
         "maxclass": "newobj",
         "patching_rect": [
          830,
          100,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          ""
         ],
         "text": "sel 1"
        }
       },
       {
        "box": {
         "id": "mira-end-message",
         "maxclass": "message",
         "patching_rect": [
          830,
          135,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "end"
        }
       },
       {
        "box": {
         "id": "mira-cue-order",
         "maxclass": "newobj",
         "patching_rect": [
          30,
          190,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "",
          "bang"
         ],
         "text": "t s b"
        }
       },
       {
        "box": {
         "id": "mira-cue-sequence",
         "maxclass": "newobj",
         "patching_rect": [
          120,
          190,
          150,
          22
         ],
         "numinlets": 5,
         "numoutlets": 4,
         "outlettype": [
          "int",
          "",
          "",
          "int"
         ],
         "text": "counter 1 2147483647"
        }
       },
       {
        "box": {
         "id": "mira-cue-pack",
         "maxclass": "newobj",
         "patching_rect": [
          300,
          190,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack s i"
        }
       },
       {
        "box": {
         "id": "mira-cue-address",
         "maxclass": "newobj",
         "patching_rect": [
          390,
          190,
          150,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend /euterpe/cue"
        }
       },
       {
        "box": {
         "id": "mira-cue-osc-note",
         "maxclass": "comment",
         "patching_rect": [
          390,
          225,
          520,
          22
         ],
         "numinlets": 1,
         "numoutlets": 0,
         "text": "pack s i → prepend /euterpe/cue sends OSC /euterpe/cue with ,si arguments."
        }
       },
       {
        "box": {
         "id": "mira-cue-sender",
         "maxclass": "newobj",
         "patching_rect": [
          570,
          190,
          190,
          22
         ],
         "numinlets": 1,
         "numoutlets": 0,
         "text": "udpsend 127.0.0.1 9003",
         "varname": "mira_loopback_cue_sender_9003"
        }
       }
      ],
      "lines": [
       {
        "patchline": {
         "source": [
          "obj-5",
          0
         ],
         "destination": [
          "mira-prev-press",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-prev-press",
          0
         ],
         "destination": [
          "mira-prev-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-6",
          0
         ],
         "destination": [
          "mira-next-press",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-next-press",
          0
         ],
         "destination": [
          "mira-next-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-7",
          0
         ],
         "destination": [
          "mira-denser-press",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-denser-press",
          0
         ],
         "destination": [
          "mira-denser-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-8",
          0
         ],
         "destination": [
          "mira-sparser-press",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-sparser-press",
          0
         ],
         "destination": [
          "mira-sparser-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-9",
          0
         ],
         "destination": [
          "mira-speak-press",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-speak-press",
          0
         ],
         "destination": [
          "mira-speak-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-10",
          0
         ],
         "destination": [
          "mira-capture-press",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-capture-press",
          0
         ],
         "destination": [
          "mira-capture-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-12",
          0
         ],
         "destination": [
          "mira-silence-press",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-silence-press",
          0
         ],
         "destination": [
          "mira-silence-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-11",
          0
         ],
         "destination": [
          "mira-freeze-press",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-freeze-press",
          0
         ],
         "destination": [
          "mira-freeze-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-4",
          0
         ],
         "destination": [
          "mira-end-press",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-end-press",
          0
         ],
         "destination": [
          "mira-end-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-prev-message",
          0
         ],
         "destination": [
          "mira-cue-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-next-message",
          0
         ],
         "destination": [
          "mira-cue-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-denser-message",
          0
         ],
         "destination": [
          "mira-cue-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-sparser-message",
          0
         ],
         "destination": [
          "mira-cue-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-speak-message",
          0
         ],
         "destination": [
          "mira-cue-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-capture-message",
          0
         ],
         "destination": [
          "mira-cue-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-silence-message",
          0
         ],
         "destination": [
          "mira-cue-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-freeze-message",
          0
         ],
         "destination": [
          "mira-cue-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-end-message",
          0
         ],
         "destination": [
          "mira-cue-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-cue-order",
          1
         ],
         "destination": [
          "mira-cue-sequence",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-cue-sequence",
          0
         ],
         "destination": [
          "mira-cue-pack",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-cue-order",
          0
         ],
         "destination": [
          "mira-cue-pack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-cue-pack",
          0
         ],
         "destination": [
          "mira-cue-address",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "mira-cue-address",
          0
         ],
         "destination": [
          "mira-cue-sender",
          0
         ]
        }
       }
      ]
     }
    }
   },
   {
    "box": {
     "id": "mira-pad-prev-one",
     "maxclass": "message",
     "patching_rect": [
      987,
      140,
      35,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "1"
    }
   },
   {
    "box": {
     "id": "mira-pad-next-one",
     "maxclass": "message",
     "patching_rect": [
      1048,
      140,
      35,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "1"
    }
   },
   {
    "box": {
     "id": "mira-pad-sparser-one",
     "maxclass": "message",
     "patching_rect": [
      1048,
      173,
      35,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "1"
    }
   },
   {
    "box": {
     "id": "mira-pad-denser-one",
     "maxclass": "message",
     "patching_rect": [
      988,
      173,
      35,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "1"
    }
   },
   {
    "box": {
     "id": "mira-pad-speak-one",
     "maxclass": "message",
     "patching_rect": [
      1163,
      64,
      35,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "1"
    }
   },
   {
    "box": {
     "id": "mira-pad-capture-one",
     "maxclass": "message",
     "patching_rect": [
      1163,
      104,
      35,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "1"
    }
   },
   {
    "box": {
     "id": "mira-pad-end-one",
     "maxclass": "message",
     "patching_rect": [
      1163,
      144,
      35,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "1"
    }
   },
   {
    "box": {
     "id": "master-toggle",
     "maxclass": "toggle",
     "patching_rect": [
      20,
      160,
      24,
      24
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "int"
     ],
     "parameter_enable": 1,
     "varname": "master_send_toggle",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_enum": [
        "off",
        "on"
       ],
       "parameter_longname": "master_send_toggle",
       "parameter_mmax": 1,
       "parameter_modmode": 0,
       "parameter_shortname": "master_send_toggle",
       "parameter_type": 2
      }
     }
    }
   },
   {
    "box": {
     "id": "master-label",
     "maxclass": "comment",
     "patching_rect": [
      50,
      162,
      260,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "MASTER SEND (OFF by default)"
    }
   },
   {
    "box": {
     "id": "monitor-toggle",
     "maxclass": "toggle",
     "patching_rect": [
      330,
      160,
      24,
      24
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "int"
     ],
     "parameter_enable": 1,
     "varname": "print_monitor_toggle",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_enum": [
        "off",
        "on"
       ],
       "parameter_longname": "print_monitor_toggle",
       "parameter_mmax": 1,
       "parameter_modmode": 0,
       "parameter_shortname": "print_monitor_toggle",
       "parameter_type": 2
      }
     }
    }
   },
   {
    "box": {
     "id": "monitor-label",
     "maxclass": "comment",
     "patching_rect": [
      360,
      162,
      360,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Print numeric OSC in Max Console (OFF)"
    }
   },
   {
    "box": {
     "id": "dsp-rate-on-load",
     "maxclass": "newobj",
     "patching_rect": [
      730,
      120,
      60,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "bang"
     ],
     "text": "loadbang"
    }
   },
   {
    "box": {
     "id": "dsp-rate-48000",
     "maxclass": "message",
     "patching_rect": [
      800,
      120,
      100,
      35
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": ";\rdsp sr 48000",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "dsp-start",
     "maxclass": "message",
     "patching_rect": [
      730,
      158,
      55,
      35
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": ";\rdsp start",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "dsp-start-label",
     "maxclass": "comment",
     "patching_rect": [
      825,
      162,
      350,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Click to start DSP manually (no loadbang)"
    }
   },
   {
    "box": {
     "id": "dsp-stop",
     "maxclass": "message",
     "patching_rect": [
      730,
      190,
      55,
      35
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": ";\rdsp stop",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "dsp-refresh-button",
     "maxclass": "button",
     "patching_rect": [
      1180,
      160,
      24,
      24
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "bang"
     ],
     "parameter_enable": 1,
     "varname": "refresh_dsp_values",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_enum": [
        "off",
        "on"
       ],
       "parameter_longname": "refresh_dsp_values",
       "parameter_mmax": 1,
       "parameter_modmode": 0,
       "parameter_shortname": "refresh_dsp_values",
       "parameter_type": 2
      }
     }
    }
   },
   {
    "box": {
     "id": "dsp-refresh-label",
     "maxclass": "comment",
     "patching_rect": [
      1210,
      162,
      470,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "After DSP start, click to refresh sample rate and the 125 ms average window"
    }
   },
   {
    "box": {
     "id": "dspstate",
     "maxclass": "newobj",
     "patching_rect": [
      1180,
      195,
      75,
      22
     ],
     "numinlets": 1,
     "numoutlets": 4,
     "outlettype": [
      "int",
      "float",
      "int",
      "int"
     ],
     "text": "dspstate~"
    }
   },
   {
    "box": {
     "id": "iac-subpatch",
     "maxclass": "newobj",
     "patching_rect": [
      1420,
      155,
      230,
      22
     ],
     "numinlets": 6,
     "numoutlets": 4,
     "outlettype": [
      "",
      "",
      "signal",
      "signal"
     ],
     "text": "p iac-midi-score-OFF",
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
      "rect": [
       50,
       50,
       1840,
       1360
      ],
      "boxes": [
       {
        "box": {
         "id": "iac-note",
         "maxclass": "comment",
         "patching_rect": [
          20,
          15,
          1050,
          24
         ],
         "numinlets": 1,
         "numoutlets": 0,
         "text": "IAC MIDI map v1 — output OFF until owner enables the Euterpe bus and MIDI-learn."
        }
       },
       {
        "box": {
         "id": "iac-owner-check",
         "maxclass": "comment",
         "patching_rect": [
          20,
          45,
          1320,
          24
         ],
         "numinlets": 1,
         "numoutlets": 0,
         "text": "OWNER CHECK: rename the IAC Driver bus to “Euterpe” in macOS Audio MIDI Setup; expected Max output port: IAC Driver Euterpe."
        }
       },
       {
        "box": {
         "id": "score-loopback-owner-check",
         "maxclass": "comment",
         "patching_rect": [
          20,
          75,
          1600,
          38
         ],
         "numinlets": 1,
         "numoutlets": 0,
         "text": "udpreceive 9002 has no documented interface-binding option and listens on all interfaces. Only the 127.0.0.1 score sender is used; OWNER CHECK: restrict access with the macOS firewall.",
         "linecount": 2
        }
       },
       {
        "box": {
         "id": "mira-cue-loopback-note",
         "maxclass": "comment",
         "patching_rect": [
          20,
          98,
          1600,
          24
         ],
         "numinlets": 1,
         "numoutlets": 0,
         "text": "Mira sends OSC /euterpe/cue ,si to 127.0.0.1:9003; meso returns /eu/status ,ifiiiiiii (drone pitch class -1 = none) on 9002."
        }
       },
       {
        "box": {
         "id": "feature-cc-contract",
         "maxclass": "comment",
         "patching_rect": [
          20,
          118,
          1600,
          38
         ],
         "numinlets": 1,
         "numoutlets": 0,
         "text": "Lottery In feature CCs: loudness −120..6 dBFS, brightness 0..24000 Hz, density 0..20 onsets/s (local 1 s count), onset 0..1, salience 0..1; each scales to 0..127.",
         "linecount": 2
        }
       },
       {
        "box": {
         "id": "iac-toggle",
         "maxclass": "toggle",
         "patching_rect": [
          125,
          120,
          24,
          24
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "parameter_enable": 0,
         "varname": "iac_enable_toggle"
        }
       },
       {
        "box": {
         "id": "iac-toggle-order",
         "maxclass": "newobj",
         "patching_rect": [
          70,
          155,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "t i i"
        }
       },
       {
        "box": {
         "id": "iac-close-select",
         "maxclass": "newobj",
         "patching_rect": [
          135,
          155,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          ""
         ],
         "text": "sel 0"
        }
       },
       {
        "box": {
         "id": "iac-toggle-label",
         "maxclass": "comment",
         "patching_rect": [
          105,
          123,
          660,
          22
         ],
         "numinlets": 1,
         "numoutlets": 0,
         "text": "Toggle opens the one master IAC gate; closing it releases notes first."
        }
       },
       {
        "box": {
         "id": "iac-close-on-load",
         "maxclass": "newobj",
         "patching_rect": [
          200,
          155,
          85,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "loadmess 0"
        }
       },
       {
        "box": {
         "id": "iac-master-gate",
         "maxclass": "newobj",
         "patching_rect": [
          325,
          155,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "gate 1",
         "varname": "iac_master_gate"
        }
       },
       {
        "box": {
         "id": "obj-7",
         "maxclass": "inlet",
         "patching_rect": [
          1690,
          190,
          45,
          22
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          "float"
         ],
         "index": 6,
         "comment": "Master enable control only; never audio"
        }
       },
       {
        "box": {
         "id": "feature-loudness-in",
         "maxclass": "inlet",
         "patching_rect": [
          20,
          230,
          45,
          22
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "index": 1,
         "comment": ""
        }
       },
       {
        "box": {
         "id": "feature-loudness-clip",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          270,
          105,
          22
         ],
         "numinlets": 3,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "clip -120. 6."
        }
       },
       {
        "box": {
         "id": "feature-loudness-scale",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          305,
          210,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "expr int(127. * ($f1 + 120.) / 126.)"
        }
       },
       {
        "box": {
         "id": "feature-loudness-target-order",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          340,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "bang"
         ],
         "text": "t i b"
        }
       },
       {
        "box": {
         "id": "feature-loudness-slew-ms",
         "maxclass": "newobj",
         "patching_rect": [
          95,
          340,
          55,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "i 2000",
         "varname": "feature_loudness_slew_ms"
        }
       },
       {
        "box": {
         "id": "feature-loudness-target-time",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          375,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack i i"
        }
       },
       {
        "box": {
         "id": "feature-loudness-line",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          410,
          55,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "",
          "bang"
         ],
         "text": "line 0."
        }
       },
       {
        "box": {
         "id": "feature-loudness-int",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          445,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "i"
        }
       },
       {
        "box": {
         "id": "feature-loudness-change",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          475,
          55,
          22
         ],
         "numinlets": 1,
         "numoutlets": 3,
         "outlettype": [
          "",
          "int",
          "int"
         ],
         "text": "change"
        }
       },
       {
        "box": {
         "id": "feature-loudness-speedlim",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          505,
          85,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "speedlim 100"
        }
       },
       {
        "box": {
         "id": "feature-loudness-cc-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          540,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 102"
        }
       },
       {
        "box": {
         "id": "feature-loudness-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          575,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "feature-brightness-in",
         "maxclass": "inlet",
         "patching_rect": [
          350,
          230,
          45,
          22
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "index": 2,
         "comment": ""
        }
       },
       {
        "box": {
         "id": "feature-brightness-clip",
         "maxclass": "newobj",
         "patching_rect": [
          350,
          270,
          105,
          22
         ],
         "numinlets": 3,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "clip 0. 24000."
        }
       },
       {
        "box": {
         "id": "feature-brightness-scale",
         "maxclass": "newobj",
         "patching_rect": [
          350,
          305,
          210,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "expr int(127. * $f1 / 24000.)"
        }
       },
       {
        "box": {
         "id": "feature-brightness-target-order",
         "maxclass": "newobj",
         "patching_rect": [
          350,
          340,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "bang"
         ],
         "text": "t i b"
        }
       },
       {
        "box": {
         "id": "feature-brightness-slew-ms",
         "maxclass": "newobj",
         "patching_rect": [
          425,
          340,
          55,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "i 2000",
         "varname": "feature_brightness_slew_ms"
        }
       },
       {
        "box": {
         "id": "feature-brightness-target-time",
         "maxclass": "newobj",
         "patching_rect": [
          350,
          375,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack i i"
        }
       },
       {
        "box": {
         "id": "feature-brightness-line",
         "maxclass": "newobj",
         "patching_rect": [
          350,
          410,
          55,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "",
          "bang"
         ],
         "text": "line 0."
        }
       },
       {
        "box": {
         "id": "feature-brightness-int",
         "maxclass": "newobj",
         "patching_rect": [
          350,
          445,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "i"
        }
       },
       {
        "box": {
         "id": "feature-brightness-change",
         "maxclass": "newobj",
         "patching_rect": [
          350,
          475,
          55,
          22
         ],
         "numinlets": 1,
         "numoutlets": 3,
         "outlettype": [
          "",
          "int",
          "int"
         ],
         "text": "change"
        }
       },
       {
        "box": {
         "id": "feature-brightness-speedlim",
         "maxclass": "newobj",
         "patching_rect": [
          350,
          505,
          85,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "speedlim 100"
        }
       },
       {
        "box": {
         "id": "feature-brightness-cc-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          350,
          540,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 103"
        }
       },
       {
        "box": {
         "id": "feature-brightness-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          350,
          575,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "feature-density-in",
         "maxclass": "inlet",
         "patching_rect": [
          680,
          230,
          45,
          22
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "index": 3,
         "comment": ""
        }
       },
       {
        "box": {
         "id": "feature-density-clip",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          270,
          105,
          22
         ],
         "numinlets": 3,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "clip 0. 20."
        }
       },
       {
        "box": {
         "id": "feature-density-scale",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          305,
          210,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "expr int(127. * $f1 / 20.)"
        }
       },
       {
        "box": {
         "id": "feature-density-target-order",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          340,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "bang"
         ],
         "text": "t i b"
        }
       },
       {
        "box": {
         "id": "feature-density-slew-ms",
         "maxclass": "newobj",
         "patching_rect": [
          755,
          340,
          55,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "i 2000",
         "varname": "feature_density_slew_ms"
        }
       },
       {
        "box": {
         "id": "feature-density-target-time",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          375,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack i i"
        }
       },
       {
        "box": {
         "id": "feature-density-line",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          410,
          55,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "",
          "bang"
         ],
         "text": "line 0."
        }
       },
       {
        "box": {
         "id": "feature-density-int",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          445,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "i"
        }
       },
       {
        "box": {
         "id": "feature-density-change",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          475,
          55,
          22
         ],
         "numinlets": 1,
         "numoutlets": 3,
         "outlettype": [
          "",
          "int",
          "int"
         ],
         "text": "change"
        }
       },
       {
        "box": {
         "id": "feature-density-speedlim",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          505,
          85,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "speedlim 100"
        }
       },
       {
        "box": {
         "id": "feature-density-cc-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          540,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 104"
        }
       },
       {
        "box": {
         "id": "feature-density-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          575,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "feature-onset-in",
         "maxclass": "inlet",
         "patching_rect": [
          1010,
          230,
          45,
          22
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "index": 4,
         "comment": ""
        }
       },
       {
        "box": {
         "id": "feature-onset-clip",
         "maxclass": "newobj",
         "patching_rect": [
          1010,
          270,
          105,
          22
         ],
         "numinlets": 3,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "clip 0. 1."
        }
       },
       {
        "box": {
         "id": "feature-onset-scale",
         "maxclass": "newobj",
         "patching_rect": [
          1010,
          305,
          210,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "expr int(127. * $f1)"
        }
       },
       {
        "box": {
         "id": "feature-onset-target-order",
         "maxclass": "newobj",
         "patching_rect": [
          1010,
          340,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "bang"
         ],
         "text": "t i b"
        }
       },
       {
        "box": {
         "id": "feature-onset-slew-ms",
         "maxclass": "newobj",
         "patching_rect": [
          1085,
          340,
          55,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "i 2000",
         "varname": "feature_onset_slew_ms"
        }
       },
       {
        "box": {
         "id": "feature-onset-target-time",
         "maxclass": "newobj",
         "patching_rect": [
          1010,
          375,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack i i"
        }
       },
       {
        "box": {
         "id": "feature-onset-line",
         "maxclass": "newobj",
         "patching_rect": [
          1010,
          410,
          55,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "",
          "bang"
         ],
         "text": "line 0."
        }
       },
       {
        "box": {
         "id": "feature-onset-int",
         "maxclass": "newobj",
         "patching_rect": [
          1010,
          445,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "i"
        }
       },
       {
        "box": {
         "id": "feature-onset-change",
         "maxclass": "newobj",
         "patching_rect": [
          1010,
          475,
          55,
          22
         ],
         "numinlets": 1,
         "numoutlets": 3,
         "outlettype": [
          "",
          "int",
          "int"
         ],
         "text": "change"
        }
       },
       {
        "box": {
         "id": "feature-onset-speedlim",
         "maxclass": "newobj",
         "patching_rect": [
          1010,
          505,
          85,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "speedlim 100"
        }
       },
       {
        "box": {
         "id": "feature-onset-cc-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1010,
          540,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 105"
        }
       },
       {
        "box": {
         "id": "feature-onset-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1010,
          575,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "feature-salience-in",
         "maxclass": "inlet",
         "patching_rect": [
          1340,
          230,
          45,
          22
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "index": 5,
         "comment": ""
        }
       },
       {
        "box": {
         "id": "feature-salience-clip",
         "maxclass": "newobj",
         "patching_rect": [
          1340,
          270,
          105,
          22
         ],
         "numinlets": 3,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "clip 0. 1."
        }
       },
       {
        "box": {
         "id": "feature-salience-scale",
         "maxclass": "newobj",
         "patching_rect": [
          1340,
          305,
          210,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "expr int(127. * $f1)"
        }
       },
       {
        "box": {
         "id": "feature-salience-target-order",
         "maxclass": "newobj",
         "patching_rect": [
          1340,
          340,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "bang"
         ],
         "text": "t i b"
        }
       },
       {
        "box": {
         "id": "feature-salience-slew-ms",
         "maxclass": "newobj",
         "patching_rect": [
          1415,
          340,
          55,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "i 2000",
         "varname": "feature_salience_slew_ms"
        }
       },
       {
        "box": {
         "id": "feature-salience-target-time",
         "maxclass": "newobj",
         "patching_rect": [
          1340,
          375,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack i i"
        }
       },
       {
        "box": {
         "id": "feature-salience-line",
         "maxclass": "newobj",
         "patching_rect": [
          1340,
          410,
          55,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "",
          "bang"
         ],
         "text": "line 0."
        }
       },
       {
        "box": {
         "id": "feature-salience-int",
         "maxclass": "newobj",
         "patching_rect": [
          1340,
          445,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "i"
        }
       },
       {
        "box": {
         "id": "feature-salience-change",
         "maxclass": "newobj",
         "patching_rect": [
          1340,
          475,
          55,
          22
         ],
         "numinlets": 1,
         "numoutlets": 3,
         "outlettype": [
          "",
          "int",
          "int"
         ],
         "text": "change"
        }
       },
       {
        "box": {
         "id": "feature-salience-speedlim",
         "maxclass": "newobj",
         "patching_rect": [
          1340,
          505,
          85,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "speedlim 100"
        }
       },
       {
        "box": {
         "id": "feature-salience-cc-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1340,
          540,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 106"
        }
       },
       {
        "box": {
         "id": "feature-salience-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1340,
          575,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "normal-cc-output-gate",
         "maxclass": "newobj",
         "patching_rect": [
          1260,
          155,
          55,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "gate 1",
         "varname": "normal_cc_output_gate"
        }
       },
       {
        "box": {
         "id": "normal-cc-open-on-load",
         "maxclass": "newobj",
         "patching_rect": [
          1260,
          185,
          85,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "loadmess 1"
        }
       },
       {
        "box": {
         "id": "score-receiver",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          600,
          190,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "udpreceive 9002",
         "varname": "score_receiver_9002"
        }
       },
       {
        "box": {
         "id": "score-address-route",
         "maxclass": "newobj",
         "patching_rect": [
          190,
          600,
          640,
          22
         ],
         "numinlets": 12,
         "numoutlets": 12,
         "outlettype": [
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          ""
         ],
         "text": "route /eu/note /eu/cc /eu/slew /eu/heartbeat /eu/alloff /eu/capture /eu/status /eu/learn /eu/learn_note /eu/sampler/load /eu/sampler/slice"
        }
       },
       {
        "box": {
         "id": "score-note-channel-route",
         "maxclass": "newobj",
         "patching_rect": [
          190,
          650,
          260,
          22
         ],
         "numinlets": 7,
         "numoutlets": 7,
         "outlettype": [
          "",
          "",
          "",
          "",
          "",
          "",
          ""
         ],
         "text": "route 1 2 3 4 5 6"
        }
       },
       {
        "box": {
         "id": "note-1-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          695,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "note-1-range-expr",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          730,
          390,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "expr ($i1 >= 0 && $i1 <= 127 && $i2 >= 0 && $i2 <= 127)"
        }
       },
       {
        "box": {
         "id": "note-1-validation-order",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          765,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "t i i"
        }
       },
       {
        "box": {
         "id": "note-1-pack",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          800,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack i i"
        }
       },
       {
        "box": {
         "id": "note-1-validation-gate",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          835,
          55,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "gate 1"
        }
       },
       {
        "box": {
         "id": "note-1-channel-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          870,
          95,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 1"
        }
       },
       {
        "box": {
         "id": "note-1-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          905,
          100,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend note"
        }
       },
       {
        "box": {
         "id": "note-2-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          295,
          695,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "note-2-range-expr",
         "maxclass": "newobj",
         "patching_rect": [
          295,
          730,
          390,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "expr ($i1 >= 0 && $i1 <= 127 && $i2 >= 0 && $i2 <= 127)"
        }
       },
       {
        "box": {
         "id": "note-2-validation-order",
         "maxclass": "newobj",
         "patching_rect": [
          295,
          765,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "t i i"
        }
       },
       {
        "box": {
         "id": "note-2-pack",
         "maxclass": "newobj",
         "patching_rect": [
          295,
          800,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack i i"
        }
       },
       {
        "box": {
         "id": "note-2-validation-gate",
         "maxclass": "newobj",
         "patching_rect": [
          295,
          835,
          55,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "gate 1"
        }
       },
       {
        "box": {
         "id": "note-2-channel-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          295,
          870,
          95,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 2"
        }
       },
       {
        "box": {
         "id": "note-2-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          295,
          905,
          100,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend note"
        }
       },
       {
        "box": {
         "id": "note-3-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          570,
          695,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "note-3-range-expr",
         "maxclass": "newobj",
         "patching_rect": [
          570,
          730,
          390,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "expr ($i1 >= 0 && $i1 <= 127 && $i2 >= 0 && $i2 <= 127)"
        }
       },
       {
        "box": {
         "id": "note-3-validation-order",
         "maxclass": "newobj",
         "patching_rect": [
          570,
          765,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "t i i"
        }
       },
       {
        "box": {
         "id": "note-3-pack",
         "maxclass": "newobj",
         "patching_rect": [
          570,
          800,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack i i"
        }
       },
       {
        "box": {
         "id": "note-3-validation-gate",
         "maxclass": "newobj",
         "patching_rect": [
          570,
          835,
          55,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "gate 1"
        }
       },
       {
        "box": {
         "id": "note-3-channel-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          570,
          870,
          95,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 3"
        }
       },
       {
        "box": {
         "id": "note-3-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          570,
          905,
          100,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend note"
        }
       },
       {
        "box": {
         "id": "note-4-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          845,
          695,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "note-4-range-expr",
         "maxclass": "newobj",
         "patching_rect": [
          845,
          730,
          390,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "expr ($i1 >= 0 && $i1 <= 127 && $i2 >= 0 && $i2 <= 127)"
        }
       },
       {
        "box": {
         "id": "note-4-validation-order",
         "maxclass": "newobj",
         "patching_rect": [
          845,
          765,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "t i i"
        }
       },
       {
        "box": {
         "id": "note-4-pack",
         "maxclass": "newobj",
         "patching_rect": [
          845,
          800,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack i i"
        }
       },
       {
        "box": {
         "id": "note-4-validation-gate",
         "maxclass": "newobj",
         "patching_rect": [
          845,
          835,
          55,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "gate 1"
        }
       },
       {
        "box": {
         "id": "note-4-channel-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          845,
          870,
          95,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 4"
        }
       },
       {
        "box": {
         "id": "note-4-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          845,
          905,
          100,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend note"
        }
       },
       {
        "box": {
         "id": "note-5-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          1120,
          695,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "note-5-range-expr",
         "maxclass": "newobj",
         "patching_rect": [
          1120,
          730,
          390,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "expr ($i1 >= 0 && $i1 <= 127 && $i2 >= 0 && $i2 <= 127)"
        }
       },
       {
        "box": {
         "id": "note-5-validation-order",
         "maxclass": "newobj",
         "patching_rect": [
          1120,
          765,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "t i i"
        }
       },
       {
        "box": {
         "id": "note-5-pack",
         "maxclass": "newobj",
         "patching_rect": [
          1120,
          800,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack i i"
        }
       },
       {
        "box": {
         "id": "note-5-validation-gate",
         "maxclass": "newobj",
         "patching_rect": [
          1120,
          835,
          55,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "gate 1"
        }
       },
       {
        "box": {
         "id": "note-5-channel-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1120,
          870,
          95,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 5"
        }
       },
       {
        "box": {
         "id": "note-5-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1120,
          905,
          100,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend note"
        }
       },
       {
        "box": {
         "id": "note-6-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          1395,
          695,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "note-6-range-expr",
         "maxclass": "newobj",
         "patching_rect": [
          1395,
          730,
          390,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "expr ($i1 >= 0 && $i1 <= 127 && $i2 >= 0 && $i2 <= 127)"
        }
       },
       {
        "box": {
         "id": "note-6-validation-order",
         "maxclass": "newobj",
         "patching_rect": [
          1395,
          765,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "t i i"
        }
       },
       {
        "box": {
         "id": "note-6-pack",
         "maxclass": "newobj",
         "patching_rect": [
          1395,
          800,
          65,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack i i"
        }
       },
       {
        "box": {
         "id": "note-6-validation-gate",
         "maxclass": "newobj",
         "patching_rect": [
          1395,
          835,
          55,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "gate 1"
        }
       },
       {
        "box": {
         "id": "note-6-channel-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1395,
          870,
          95,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 6"
        }
       },
       {
        "box": {
         "id": "note-6-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1395,
          905,
          100,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend note"
        }
       },
       {
        "box": {
         "id": "score-cc-map-route",
         "maxclass": "newobj",
         "patching_rect": [
          500,
          650,
          700,
          22
         ],
         "numinlets": 16,
         "numoutlets": 16,
         "outlettype": [
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          ""
         ],
         "text": "route 8 9 10 11 15 16 17 18 19 107 108 109 110 111 112"
        }
       },
       {
        "box": {
         "id": "score-cc-8-range",
         "maxclass": "newobj",
         "patching_rect": [
          500,
          695,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "split 0 127"
        }
       },
       {
        "box": {
         "id": "score-cc-8-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          500,
          730,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 8"
        }
       },
       {
        "box": {
         "id": "score-cc-8-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          500,
          765,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "score-cc-9-range",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          695,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "split 0 127"
        }
       },
       {
        "box": {
         "id": "score-cc-9-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          730,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 9"
        }
       },
       {
        "box": {
         "id": "score-cc-9-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          765,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "score-cc-10-range",
         "maxclass": "newobj",
         "patching_rect": [
          860,
          695,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "split 0 127"
        }
       },
       {
        "box": {
         "id": "score-cc-10-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          860,
          730,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 10"
        }
       },
       {
        "box": {
         "id": "score-cc-10-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          860,
          765,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "score-cc-11-range",
         "maxclass": "newobj",
         "patching_rect": [
          1040,
          695,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "split 0 127"
        }
       },
       {
        "box": {
         "id": "score-cc-11-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1040,
          730,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 11"
        }
       },
       {
        "box": {
         "id": "score-cc-11-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1040,
          765,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "score-cc-15-range",
         "maxclass": "newobj",
         "patching_rect": [
          1220,
          695,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "split 0 127"
        }
       },
       {
        "box": {
         "id": "score-cc-15-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1220,
          730,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 15"
        }
       },
       {
        "box": {
         "id": "score-cc-15-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1220,
          765,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "score-cc-16-range",
         "maxclass": "newobj",
         "patching_rect": [
          1400,
          695,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "split 0 127"
        }
       },
       {
        "box": {
         "id": "score-cc-16-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1400,
          730,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 16"
        }
       },
       {
        "box": {
         "id": "score-cc-16-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1400,
          765,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "score-cc-17-range",
         "maxclass": "newobj",
         "patching_rect": [
          1580,
          695,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "split 0 127"
        }
       },
       {
        "box": {
         "id": "score-cc-17-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1580,
          730,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 17"
        }
       },
       {
        "box": {
         "id": "score-cc-17-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1580,
          765,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "score-cc-18-range",
         "maxclass": "newobj",
         "patching_rect": [
          500,
          805,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "split 0 127"
        }
       },
       {
        "box": {
         "id": "score-cc-18-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          500,
          840,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 18"
        }
       },
       {
        "box": {
         "id": "score-cc-18-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          500,
          875,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "score-cc-19-range",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          805,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "split 0 127"
        }
       },
       {
        "box": {
         "id": "score-cc-19-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          840,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 19"
        }
       },
       {
        "box": {
         "id": "score-cc-19-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          875,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "score-cc-107-range",
         "maxclass": "newobj",
         "patching_rect": [
          860,
          805,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "split 0 127"
        }
       },
       {
        "box": {
         "id": "score-cc-107-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          860,
          840,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 107"
        }
       },
       {
        "box": {
         "id": "score-cc-107-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          860,
          875,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "score-cc-108-range",
         "maxclass": "newobj",
         "patching_rect": [
          1040,
          805,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "split 0 127"
        }
       },
       {
        "box": {
         "id": "score-cc-108-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1040,
          840,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 108"
        }
       },
       {
        "box": {
         "id": "score-cc-108-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1040,
          875,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "score-cc-109-range",
         "maxclass": "newobj",
         "patching_rect": [
          1220,
          805,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "split 0 127"
        }
       },
       {
        "box": {
         "id": "score-cc-109-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1220,
          840,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 109"
        }
       },
       {
        "box": {
         "id": "score-cc-109-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1220,
          875,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "score-cc-110-range",
         "maxclass": "newobj",
         "patching_rect": [
          1400,
          805,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "split 0 127"
        }
       },
       {
        "box": {
         "id": "score-cc-110-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1400,
          840,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 110"
        }
       },
       {
        "box": {
         "id": "score-cc-110-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1400,
          875,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "score-cc-111-range",
         "maxclass": "newobj",
         "patching_rect": [
          1580,
          805,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "split 0 127"
        }
       },
       {
        "box": {
         "id": "score-cc-111-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1580,
          840,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 111"
        }
       },
       {
        "box": {
         "id": "score-cc-111-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1580,
          875,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "score-cc-112-range",
         "maxclass": "newobj",
         "patching_rect": [
          500,
          915,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "split 0 127"
        }
       },
       {
        "box": {
         "id": "score-cc-112-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          500,
          950,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend 112"
        }
       },
       {
        "box": {
         "id": "score-cc-112-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          500,
          985,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "score-slew-map-route",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          980,
          900,
          22
         ],
         "numinlets": 21,
         "numoutlets": 21,
         "outlettype": [
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          "",
          ""
         ],
         "text": "route 8 9 10 11 15 16 17 18 19 102 103 104 105 106 107 108 109 110 111 112"
        }
       },
       {
        "box": {
         "id": "feature-loudness-slew-select",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          1020,
          240,
          22
         ],
         "numinlets": 6,
         "numoutlets": 6,
         "outlettype": [
          "bang",
          "bang",
          "bang",
          "bang",
          "bang",
          ""
         ],
         "text": "sel 1. 1.5. 2. 3. 5."
        }
       },
       {
        "box": {
         "id": "feature-loudness-slew-ms-message-1000",
         "maxclass": "message",
         "patching_rect": [
          20,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "1000"
        }
       },
       {
        "box": {
         "id": "feature-loudness-slew-ms-message-1500",
         "maxclass": "message",
         "patching_rect": [
          75,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "1500"
        }
       },
       {
        "box": {
         "id": "feature-loudness-slew-ms-message-2000",
         "maxclass": "message",
         "patching_rect": [
          130,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "2000"
        }
       },
       {
        "box": {
         "id": "feature-loudness-slew-ms-message-3000",
         "maxclass": "message",
         "patching_rect": [
          185,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "3000"
        }
       },
       {
        "box": {
         "id": "feature-loudness-slew-ms-message-5000",
         "maxclass": "message",
         "patching_rect": [
          240,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "5000"
        }
       },
       {
        "box": {
         "id": "feature-brightness-slew-select",
         "maxclass": "newobj",
         "patching_rect": [
          350,
          1020,
          240,
          22
         ],
         "numinlets": 6,
         "numoutlets": 6,
         "outlettype": [
          "bang",
          "bang",
          "bang",
          "bang",
          "bang",
          ""
         ],
         "text": "sel 1. 1.5. 2. 3. 5."
        }
       },
       {
        "box": {
         "id": "feature-brightness-slew-ms-message-1000",
         "maxclass": "message",
         "patching_rect": [
          350,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "1000"
        }
       },
       {
        "box": {
         "id": "feature-brightness-slew-ms-message-1500",
         "maxclass": "message",
         "patching_rect": [
          405,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "1500"
        }
       },
       {
        "box": {
         "id": "feature-brightness-slew-ms-message-2000",
         "maxclass": "message",
         "patching_rect": [
          460,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "2000"
        }
       },
       {
        "box": {
         "id": "feature-brightness-slew-ms-message-3000",
         "maxclass": "message",
         "patching_rect": [
          515,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "3000"
        }
       },
       {
        "box": {
         "id": "feature-brightness-slew-ms-message-5000",
         "maxclass": "message",
         "patching_rect": [
          570,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "5000"
        }
       },
       {
        "box": {
         "id": "feature-density-slew-select",
         "maxclass": "newobj",
         "patching_rect": [
          680,
          1020,
          240,
          22
         ],
         "numinlets": 6,
         "numoutlets": 6,
         "outlettype": [
          "bang",
          "bang",
          "bang",
          "bang",
          "bang",
          ""
         ],
         "text": "sel 1. 1.5. 2. 3. 5."
        }
       },
       {
        "box": {
         "id": "feature-density-slew-ms-message-1000",
         "maxclass": "message",
         "patching_rect": [
          680,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "1000"
        }
       },
       {
        "box": {
         "id": "feature-density-slew-ms-message-1500",
         "maxclass": "message",
         "patching_rect": [
          735,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "1500"
        }
       },
       {
        "box": {
         "id": "feature-density-slew-ms-message-2000",
         "maxclass": "message",
         "patching_rect": [
          790,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "2000"
        }
       },
       {
        "box": {
         "id": "feature-density-slew-ms-message-3000",
         "maxclass": "message",
         "patching_rect": [
          845,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "3000"
        }
       },
       {
        "box": {
         "id": "feature-density-slew-ms-message-5000",
         "maxclass": "message",
         "patching_rect": [
          900,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "5000"
        }
       },
       {
        "box": {
         "id": "feature-onset-slew-select",
         "maxclass": "newobj",
         "patching_rect": [
          1010,
          1020,
          240,
          22
         ],
         "numinlets": 6,
         "numoutlets": 6,
         "outlettype": [
          "bang",
          "bang",
          "bang",
          "bang",
          "bang",
          ""
         ],
         "text": "sel 1. 1.5. 2. 3. 5."
        }
       },
       {
        "box": {
         "id": "feature-onset-slew-ms-message-1000",
         "maxclass": "message",
         "patching_rect": [
          1010,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "1000"
        }
       },
       {
        "box": {
         "id": "feature-onset-slew-ms-message-1500",
         "maxclass": "message",
         "patching_rect": [
          1065,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "1500"
        }
       },
       {
        "box": {
         "id": "feature-onset-slew-ms-message-2000",
         "maxclass": "message",
         "patching_rect": [
          1120,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "2000"
        }
       },
       {
        "box": {
         "id": "feature-onset-slew-ms-message-3000",
         "maxclass": "message",
         "patching_rect": [
          1175,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "3000"
        }
       },
       {
        "box": {
         "id": "feature-onset-slew-ms-message-5000",
         "maxclass": "message",
         "patching_rect": [
          1230,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "5000"
        }
       },
       {
        "box": {
         "id": "feature-salience-slew-select",
         "maxclass": "newobj",
         "patching_rect": [
          1340,
          1020,
          240,
          22
         ],
         "numinlets": 6,
         "numoutlets": 6,
         "outlettype": [
          "bang",
          "bang",
          "bang",
          "bang",
          "bang",
          ""
         ],
         "text": "sel 1. 1.5. 2. 3. 5."
        }
       },
       {
        "box": {
         "id": "feature-salience-slew-ms-message-1000",
         "maxclass": "message",
         "patching_rect": [
          1340,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "1000"
        }
       },
       {
        "box": {
         "id": "feature-salience-slew-ms-message-1500",
         "maxclass": "message",
         "patching_rect": [
          1395,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "1500"
        }
       },
       {
        "box": {
         "id": "feature-salience-slew-ms-message-2000",
         "maxclass": "message",
         "patching_rect": [
          1450,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "2000"
        }
       },
       {
        "box": {
         "id": "feature-salience-slew-ms-message-3000",
         "maxclass": "message",
         "patching_rect": [
          1505,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "3000"
        }
       },
       {
        "box": {
         "id": "feature-salience-slew-ms-message-5000",
         "maxclass": "message",
         "patching_rect": [
          1560,
          1055,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "5000"
        }
       },
       {
        "box": {
         "id": "learn-request-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          1090,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "learn-request-order",
         "maxclass": "newobj",
         "patching_rect": [
          110,
          1090,
          45,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "",
          ""
         ],
         "text": "t l l"
        }
       },
       {
        "box": {
         "id": "learn-request-store-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          170,
          1090,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "learn-request-check-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          260,
          1090,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "learn-request-range",
         "maxclass": "newobj",
         "patching_rect": [
          350,
          1090,
          700,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "expr (($i1 == 8 || $i1 == 9 || $i1 == 10 || $i1 == 11 || $i1 == 15 || $i1 == 16 || $i1 == 17 || $i1 == 18 || $i1 == 19 || $i1 == 102 || $i1 == 103 || $i1 == 104 || $i1 == 105 || $i1 == 106 || $i1 == 107 || $i1 == 108 || $i1 == 109 || $i1 == 110 || $i1 == 111 || $i1 == 112) && $i2 >= 1 && $i2 <= 20)"
        }
       },
       {
        "box": {
         "id": "learn-request-valid",
         "maxclass": "newobj",
         "patching_rect": [
          1070,
          1090,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          ""
         ],
         "text": "sel 1"
        }
       },
       {
        "box": {
         "id": "learn-current-cc",
         "maxclass": "newobj",
         "patching_rect": [
          170,
          1125,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "i 0"
        }
       },
       {
        "box": {
         "id": "learn-current-seconds",
         "maxclass": "newobj",
         "patching_rect": [
          230,
          1125,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "i 0"
        }
       },
       {
        "box": {
         "id": "learn-request-start",
         "maxclass": "newobj",
         "patching_rect": [
          1130,
          1090,
          55,
          22
         ],
         "numinlets": 1,
         "numoutlets": 3,
         "outlettype": [
          "bang",
          "bang",
          "bang"
         ],
         "text": "t b b b"
        }
       },
       {
        "box": {
         "id": "learn-duration-ms",
         "maxclass": "newobj",
         "patching_rect": [
          230,
          1160,
          150,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "expr int($i1 * 1000)"
        }
       },
       {
        "box": {
         "id": "learn-duration-delay",
         "maxclass": "newobj",
         "patching_rect": [
          390,
          1160,
          85,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "bang"
         ],
         "text": "delay 10000"
        }
       },
       {
        "box": {
         "id": "learn-run",
         "maxclass": "newobj",
         "patching_rect": [
          1220,
          1090,
          65,
          22
         ],
         "numinlets": 1,
         "numoutlets": 4,
         "outlettype": [
          "bang",
          "bang",
          "bang",
          "bang"
         ],
         "text": "t b b b b"
        }
       },
       {
        "box": {
         "id": "learn-timers-stop",
         "maxclass": "message",
         "patching_rect": [
          1290,
          1090,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "stop"
        }
       },
       {
        "box": {
         "id": "learn-normal-cc-close",
         "maxclass": "message",
         "patching_rect": [
          1345,
          1090,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "0"
        }
       },
       {
        "box": {
         "id": "learn-sweep-message",
         "maxclass": "message",
         "patching_rect": [
          1390,
          1090,
          150,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "0, 127 1000, 0 1000"
        }
       },
       {
        "box": {
         "id": "learn-timers-start",
         "maxclass": "newobj",
         "patching_rect": [
          1550,
          1090,
          45,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          "bang"
         ],
         "text": "t b b"
        }
       },
       {
        "box": {
         "id": "learn-metro-on",
         "maxclass": "message",
         "patching_rect": [
          1605,
          1090,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "1"
        }
       },
       {
        "box": {
         "id": "learn-sweep-metro",
         "maxclass": "newobj",
         "patching_rect": [
          1650,
          1090,
          90,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "bang"
         ],
         "text": "metro 2000"
        }
       },
       {
        "box": {
         "id": "learn-sweep-line",
         "maxclass": "newobj",
         "patching_rect": [
          1390,
          1130,
          55,
          22
         ],
         "numinlets": 3,
         "numoutlets": 2,
         "outlettype": [
          "",
          "bang"
         ],
         "text": "line 0."
        }
       },
       {
        "box": {
         "id": "learn-sweep-value-order",
         "maxclass": "newobj",
         "patching_rect": [
          1550,
          1130,
          45,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          "int"
         ],
         "text": "t b i"
        }
       },
       {
        "box": {
         "id": "learn-sweep-cc-store",
         "maxclass": "newobj",
         "patching_rect": [
          1610,
          1130,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "i 0"
        }
       },
       {
        "box": {
         "id": "learn-sweep-pack",
         "maxclass": "newobj",
         "patching_rect": [
          1670,
          1130,
          60,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack i i"
        }
       },
       {
        "box": {
         "id": "learn-sweep-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1740,
          1130,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend cc"
        }
       },
       {
        "box": {
         "id": "learn-sweep-rate-limit",
         "maxclass": "newobj",
         "patching_rect": [
          1450,
          1130,
          85,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "speedlim 50"
        }
       },
       {
        "box": {
         "id": "learn-finish",
         "maxclass": "newobj",
         "patching_rect": [
          1220,
          1170,
          55,
          22
         ],
         "numinlets": 1,
         "numoutlets": 3,
         "outlettype": [
          "bang",
          "bang",
          "bang"
         ],
         "text": "t b b b"
        }
       },
       {
        "box": {
         "id": "learn-normal-cc-open",
         "maxclass": "message",
         "patching_rect": [
          1345,
          1170,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "1"
        }
       },
       {
        "box": {
         "id": "learn-sweep-zero",
         "maxclass": "message",
         "patching_rect": [
          1390,
          1170,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "0"
        }
       },
       {
        "box": {
         "id": "learn-request-pack",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          1055,
          60,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack i i"
        }
       },
       {
        "box": {
         "id": "learn-note-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          1210,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "learn-note-channel-order",
         "maxclass": "newobj",
         "patching_rect": [
          70,
          1245,
          55,
          22
         ],
         "numinlets": 1,
         "numoutlets": 3,
         "outlettype": [
          "int",
          "int",
          "int"
         ],
         "text": "t i i i"
        }
       },
       {
        "box": {
         "id": "learn-note-range",
         "maxclass": "newobj",
         "patching_rect": [
          110,
          1210,
          650,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "expr (($i1 == 1 || $i1 == 2 || $i1 == 3 || $i1 == 4 || $i1 == 5 || $i1 == 6) && $i2 >= 0 && $i2 <= 127)"
        }
       },
       {
        "box": {
         "id": "learn-note-valid",
         "maxclass": "newobj",
         "patching_rect": [
          780,
          1210,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          ""
         ],
         "text": "sel 1"
        }
       },
       {
        "box": {
         "id": "learn-note-on-channel",
         "maxclass": "newobj",
         "patching_rect": [
          840,
          1245,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "i 0"
        }
       },
       {
        "box": {
         "id": "learn-note-off-channel",
         "maxclass": "newobj",
         "patching_rect": [
          900,
          1245,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "i 0"
        }
       },
       {
        "box": {
         "id": "learn-note-on-pack",
         "maxclass": "newobj",
         "patching_rect": [
          960,
          1245,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack i i i"
        }
       },
       {
        "box": {
         "id": "learn-note-off-pack",
         "maxclass": "newobj",
         "patching_rect": [
          1050,
          1245,
          75,
          22
         ],
         "numinlets": 3,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack i i i"
        }
       },
       {
        "box": {
         "id": "learn-note-on-velocity",
         "maxclass": "newobj",
         "patching_rect": [
          960,
          1280,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "loadmess 100"
        }
       },
       {
        "box": {
         "id": "learn-note-off-velocity",
         "maxclass": "newobj",
         "patching_rect": [
          1050,
          1280,
          85,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "loadmess 0"
        }
       },
       {
        "box": {
         "id": "learn-note-on-order",
         "maxclass": "newobj",
         "patching_rect": [
          1140,
          1245,
          45,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "",
          "bang"
         ],
         "text": "t l b"
        }
       },
       {
        "box": {
         "id": "learn-note-delay",
         "maxclass": "newobj",
         "patching_rect": [
          1200,
          1245,
          80,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "bang"
         ],
         "text": "delay 1000"
        }
       },
       {
        "box": {
         "id": "learn-note-on-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1290,
          1245,
          95,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend note"
        }
       },
       {
        "box": {
         "id": "learn-note-off-type-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1390,
          1245,
          95,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend note"
        }
       },
       {
        "box": {
         "id": "score-output-route",
         "maxclass": "newobj",
         "patching_rect": [
          390,
          1140,
          100,
          22
         ],
         "numinlets": 3,
         "numoutlets": 3,
         "outlettype": [
          "",
          "",
          ""
         ],
         "text": "route note cc"
        }
       },
       {
        "box": {
         "id": "score-note-output-channel-route",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          1190,
          260,
          22
         ],
         "numinlets": 7,
         "numoutlets": 7,
         "outlettype": [
          "",
          "",
          "",
          "",
          "",
          "",
          ""
         ],
         "text": "route 1 2 3 4 5 6"
        }
       },
       {
        "box": {
         "id": "note-output-1-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          1230,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "note-output-1-flush",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          1270,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "flush",
         "varname": "held_notes_channel_1"
        }
       },
       {
        "box": {
         "id": "note-output-1-noteout",
         "maxclass": "newobj",
         "patching_rect": [
          95,
          1270,
          210,
          22
         ],
         "numinlets": 3,
         "numoutlets": 0,
         "text": "noteout \"IAC Driver Euterpe\" 1"
        }
       },
       {
        "box": {
         "id": "note-output-2-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          295,
          1230,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "note-output-2-flush",
         "maxclass": "newobj",
         "patching_rect": [
          295,
          1270,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "flush",
         "varname": "held_notes_channel_2"
        }
       },
       {
        "box": {
         "id": "note-output-2-noteout",
         "maxclass": "newobj",
         "patching_rect": [
          370,
          1270,
          210,
          22
         ],
         "numinlets": 3,
         "numoutlets": 0,
         "text": "noteout \"IAC Driver Euterpe\" 2"
        }
       },
       {
        "box": {
         "id": "note-output-3-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          570,
          1230,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "note-output-3-flush",
         "maxclass": "newobj",
         "patching_rect": [
          570,
          1270,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "flush",
         "varname": "held_notes_channel_3"
        }
       },
       {
        "box": {
         "id": "note-output-3-noteout",
         "maxclass": "newobj",
         "patching_rect": [
          645,
          1270,
          210,
          22
         ],
         "numinlets": 3,
         "numoutlets": 0,
         "text": "noteout \"IAC Driver Euterpe\" 3"
        }
       },
       {
        "box": {
         "id": "note-output-4-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          845,
          1230,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "note-output-4-flush",
         "maxclass": "newobj",
         "patching_rect": [
          845,
          1270,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "flush",
         "varname": "held_notes_channel_4"
        }
       },
       {
        "box": {
         "id": "note-output-4-noteout",
         "maxclass": "newobj",
         "patching_rect": [
          920,
          1270,
          210,
          22
         ],
         "numinlets": 3,
         "numoutlets": 0,
         "text": "noteout \"IAC Driver Euterpe\" 4"
        }
       },
       {
        "box": {
         "id": "note-output-5-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          1120,
          1230,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "note-output-5-flush",
         "maxclass": "newobj",
         "patching_rect": [
          1120,
          1270,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "flush",
         "varname": "held_notes_channel_5"
        }
       },
       {
        "box": {
         "id": "note-output-5-noteout",
         "maxclass": "newobj",
         "patching_rect": [
          1195,
          1270,
          210,
          22
         ],
         "numinlets": 3,
         "numoutlets": 0,
         "text": "noteout \"IAC Driver Euterpe\" 5"
        }
       },
       {
        "box": {
         "id": "note-output-6-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          1395,
          1230,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "note-output-6-flush",
         "maxclass": "newobj",
         "patching_rect": [
          1395,
          1270,
          50,
          22
         ],
         "numinlets": 2,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "flush",
         "varname": "held_notes_channel_6"
        }
       },
       {
        "box": {
         "id": "note-output-6-noteout",
         "maxclass": "newobj",
         "patching_rect": [
          1470,
          1270,
          210,
          22
         ],
         "numinlets": 3,
         "numoutlets": 0,
         "text": "noteout \"IAC Driver Euterpe\" 6"
        }
       },
       {
        "box": {
         "id": "score-cc-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          500,
          1190,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "int",
          "int"
         ],
         "text": "unpack i i"
        }
       },
       {
        "box": {
         "id": "score-cc-value-store",
         "maxclass": "newobj",
         "patching_rect": [
          600,
          1230,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "i 0"
        }
       },
       {
        "box": {
         "id": "score-cc-controller-order",
         "maxclass": "newobj",
         "patching_rect": [
          660,
          1230,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          "int"
         ],
         "text": "t b i"
        }
       },
       {
        "box": {
         "id": "score-cc-channel-load",
         "maxclass": "newobj",
         "patching_rect": [
          720,
          1230,
          115,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "loadmess 16"
        }
       },
       {
        "box": {
         "id": "score-cc-ctlout",
         "maxclass": "newobj",
         "patching_rect": [
          850,
          1230,
          230,
          22
         ],
         "numinlets": 3,
         "numoutlets": 0,
         "text": "ctlout \"IAC Driver Euterpe\""
        }
       },
       {
        "box": {
         "id": "heartbeat-order",
         "maxclass": "newobj",
         "patching_rect": [
          950,
          650,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          "bang"
         ],
         "text": "t b b"
        }
       },
       {
        "box": {
         "id": "heartbeat-stop",
         "maxclass": "message",
         "patching_rect": [
          1020,
          685,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "stop"
        }
       },
       {
        "box": {
         "id": "heartbeat-delay",
         "maxclass": "newobj",
         "patching_rect": [
          1090,
          685,
          80,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "bang"
         ],
         "text": "delay 3000",
         "varname": "meso_heartbeat_watchdog"
        }
       },
       {
        "box": {
         "id": "release-all",
         "maxclass": "newobj",
         "patching_rect": [
          1200,
          650,
          300,
          22
         ],
         "numinlets": 1,
         "numoutlets": 14,
         "outlettype": [
          "bang",
          "bang",
          "bang",
          "bang",
          "bang",
          "bang",
          "bang",
          "bang",
          "bang",
          "bang",
          "bang",
          "bang",
          "bang",
          "bang"
         ],
         "text": "t b b b b b b b b b b b b b b",
         "varname": "release_all_notes_and_cc123"
        }
       },
       {
        "box": {
         "id": "learn-note-stop",
         "maxclass": "message",
         "patching_rect": [
          1510,
          650,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "stop"
        }
       },
       {
        "box": {
         "id": "alloff-1-message",
         "maxclass": "message",
         "patching_rect": [
          1200,
          730,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "0"
        }
       },
       {
        "box": {
         "id": "alloff-1-ctlout",
         "maxclass": "newobj",
         "patching_rect": [
          1200,
          765,
          230,
          22
         ],
         "numinlets": 3,
         "numoutlets": 0,
         "text": "ctlout \"IAC Driver Euterpe\" 123 1"
        }
       },
       {
        "box": {
         "id": "alloff-2-message",
         "maxclass": "message",
         "patching_rect": [
          1310,
          730,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "0"
        }
       },
       {
        "box": {
         "id": "alloff-2-ctlout",
         "maxclass": "newobj",
         "patching_rect": [
          1310,
          765,
          230,
          22
         ],
         "numinlets": 3,
         "numoutlets": 0,
         "text": "ctlout \"IAC Driver Euterpe\" 123 2"
        }
       },
       {
        "box": {
         "id": "alloff-3-message",
         "maxclass": "message",
         "patching_rect": [
          1420,
          730,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "0"
        }
       },
       {
        "box": {
         "id": "alloff-3-ctlout",
         "maxclass": "newobj",
         "patching_rect": [
          1420,
          765,
          230,
          22
         ],
         "numinlets": 3,
         "numoutlets": 0,
         "text": "ctlout \"IAC Driver Euterpe\" 123 3"
        }
       },
       {
        "box": {
         "id": "alloff-4-message",
         "maxclass": "message",
         "patching_rect": [
          1530,
          730,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "0"
        }
       },
       {
        "box": {
         "id": "alloff-4-ctlout",
         "maxclass": "newobj",
         "patching_rect": [
          1530,
          765,
          230,
          22
         ],
         "numinlets": 3,
         "numoutlets": 0,
         "text": "ctlout \"IAC Driver Euterpe\" 123 4"
        }
       },
       {
        "box": {
         "id": "alloff-5-message",
         "maxclass": "message",
         "patching_rect": [
          1640,
          730,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "0"
        }
       },
       {
        "box": {
         "id": "alloff-5-ctlout",
         "maxclass": "newobj",
         "patching_rect": [
          1640,
          765,
          230,
          22
         ],
         "numinlets": 3,
         "numoutlets": 0,
         "text": "ctlout \"IAC Driver Euterpe\" 123 5"
        }
       },
       {
        "box": {
         "id": "alloff-6-message",
         "maxclass": "message",
         "patching_rect": [
          1750,
          730,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "0"
        }
       },
       {
        "box": {
         "id": "alloff-6-ctlout",
         "maxclass": "newobj",
         "patching_rect": [
          1750,
          765,
          230,
          22
         ],
         "numinlets": 3,
         "numoutlets": 0,
         "text": "ctlout \"IAC Driver Euterpe\" 123 6"
        }
       },
       {
        "box": {
         "id": "capture-duration-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          700,
          1310,
          120,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend duration"
        }
       },
       {
        "box": {
         "id": "capture-task-7-stub-outlet",
         "maxclass": "outlet",
         "patching_rect": [
          20,
          1340,
          45,
          22
         ],
         "numinlets": 1,
         "numoutlets": 0,
         "comment": "",
         "index": 1
        }
       },
       {
        "box": {
         "id": "meso-status-outlet",
         "maxclass": "outlet",
         "patching_rect": [
          20,
          1380,
          35,
          22
         ],
         "numinlets": 1,
         "numoutlets": 0,
         "comment": "Meso /eu/status OSC summary",
         "index": 2
        }
       },
       {
        "box": {
         "id": "sampler-subpatch",
         "maxclass": "newobj",
         "patching_rect": [
          1520,
          1740,
          195,
          22
         ],
         "numinlets": 5,
         "numoutlets": 2,
         "outlettype": [
          "signal",
          "signal"
         ],
         "text": "p euterpe-slice-sampler",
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
          "rect": [
           50,
           50,
           1900,
           1600
          ],
          "boxes": [
           {
            "box": {
             "id": "sampler-load-input",
             "maxclass": "inlet",
             "patching_rect": [
              20,
              20,
              45,
              22
             ],
             "numinlets": 0,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "index": 1,
             "comment": ""
            }
           },
           {
            "box": {
             "id": "sampler-load-inlet-prepend",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              55,
              105,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "prepend load"
            }
           },
           {
            "box": {
             "id": "sampler-slice-input",
             "maxclass": "inlet",
             "patching_rect": [
              120,
              20,
              45,
              22
             ],
             "numinlets": 0,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "index": 2,
             "comment": ""
            }
           },
           {
            "box": {
             "id": "sampler-slice-inlet-prepend",
             "maxclass": "newobj",
             "patching_rect": [
              120,
              55,
              105,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "prepend slice"
            }
           },
           {
            "box": {
             "id": "sampler-master-input",
             "maxclass": "inlet",
             "patching_rect": [
              220,
              20,
              45,
              22
             ],
             "numinlets": 0,
             "numoutlets": 1,
             "outlettype": [
              "float"
             ],
             "comment": "Master enable control only; routes to the gain ramp",
             "index": 3
            }
           },
           {
            "box": {
             "id": "sampler-master-inlet-prepend",
             "maxclass": "newobj",
             "patching_rect": [
              220,
              55,
              105,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "prepend master"
            }
           },
           {
            "box": {
             "id": "sampler-alloff-input",
             "maxclass": "inlet",
             "patching_rect": [
              320,
              20,
              45,
              22
             ],
             "numinlets": 0,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "index": 4,
             "comment": ""
            }
           },
           {
            "box": {
             "id": "sampler-alloff-inlet-prepend",
             "maxclass": "newobj",
             "patching_rect": [
              320,
              55,
              105,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "prepend alloff"
            }
           },
           {
            "box": {
             "id": "sampler-status-input",
             "maxclass": "inlet",
             "patching_rect": [
              420,
              20,
              45,
              22
             ],
             "numinlets": 0,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "index": 5,
             "comment": ""
            }
           },
           {
            "box": {
             "id": "sampler-status-inlet-prepend",
             "maxclass": "newobj",
             "patching_rect": [
              420,
              55,
              105,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "prepend status"
            }
           },
           {
            "box": {
             "id": "sampler-control",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              110,
              190,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "v8 euterpe_sampler.js",
             "varname": "euterpe_sampler_control"
            }
           },
           {
            "box": {
             "id": "sampler-load-patch-path",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              150,
              95,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "loadmess path"
            }
           },
           {
            "box": {
             "id": "sampler-thispatcher",
             "maxclass": "newobj",
             "patching_rect": [
              125,
              150,
              90,
              22
             ],
             "numinlets": 1,
             "numoutlets": 2,
             "outlettype": [
              "",
              "symbol"
             ],
             "text": "thispatcher"
            }
           },
           {
            "box": {
             "id": "sampler-path-prepend",
             "maxclass": "newobj",
             "patching_rect": [
              220,
              150,
              125,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "prepend patchdir"
            }
           },
           {
            "box": {
             "id": "sampler-ack-address",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              190,
              190,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "prepend /eu/sampler/loaded"
            }
           },
           {
            "box": {
             "id": "sampler-ack-sender",
             "maxclass": "newobj",
             "patching_rect": [
              225,
              190,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "udpsend 127.0.0.1 9004",
             "varname": "sampler_ack_sender_9004"
            }
           },
           {
            "box": {
             "id": "sampler-slot-blake_a-label",
             "maxclass": "comment",
             "patching_rect": [
              20,
              250,
              450,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "blake-a: fixed buffer; one voice; trigger fade 5 ms"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-blake_a",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              280,
              265,
              22
             ],
             "numinlets": 1,
             "numoutlets": 2,
             "outlettype": [
              "float",
              "bang"
             ],
             "text": "buffer~ euterpe_sampler_blake_a 1000 2",
             "varname": "blake_a_bounded_buffer"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-done-blake_a",
             "maxclass": "message",
             "patching_rect": [
              300,
              280,
              190,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "bufferdone blake-a"
            }
           },
           {
            "box": {
             "id": "sampler-groove-blake_a",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              315,
              245,
              22
             ],
             "numinlets": 3,
             "numoutlets": 2,
             "outlettype": [
              "signal",
              "signal"
             ],
             "text": "groove~ euterpe_sampler_blake_a 2 @loop 0",
             "varname": "blake_a_sampler_voice"
            }
           },
           {
            "box": {
             "id": "sampler-position-blake_a",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              350,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_blake_a_position"
            }
           },
           {
            "box": {
             "id": "sampler-rate-blake_a",
             "maxclass": "newobj",
             "patching_rect": [
              240,
              350,
              170,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_blake_a_rate"
            }
           },
           {
            "box": {
             "id": "sampler-rate-signal-blake_a",
             "maxclass": "newobj",
             "patching_rect": [
              420,
              350,
              65,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "sig~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-gain-blake_a",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              385,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_blake_a_gain"
            }
           },
           {
            "box": {
             "id": "sampler-gain-line-blake_a",
             "maxclass": "newobj",
             "patching_rect": [
              240,
              385,
              70,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "line~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-left-multiply-blake_a",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              420,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-right-multiply-blake_a",
             "maxclass": "newobj",
             "patching_rect": [
              85,
              420,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-slot-blake_b-label",
             "maxclass": "comment",
             "patching_rect": [
              610,
              250,
              450,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "blake-b: fixed buffer; one voice; trigger fade 5 ms"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-blake_b",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              280,
              265,
              22
             ],
             "numinlets": 1,
             "numoutlets": 2,
             "outlettype": [
              "float",
              "bang"
             ],
             "text": "buffer~ euterpe_sampler_blake_b 1000 2",
             "varname": "blake_b_bounded_buffer"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-done-blake_b",
             "maxclass": "message",
             "patching_rect": [
              890,
              280,
              190,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "bufferdone blake-b"
            }
           },
           {
            "box": {
             "id": "sampler-groove-blake_b",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              315,
              245,
              22
             ],
             "numinlets": 3,
             "numoutlets": 2,
             "outlettype": [
              "signal",
              "signal"
             ],
             "text": "groove~ euterpe_sampler_blake_b 2 @loop 0",
             "varname": "blake_b_sampler_voice"
            }
           },
           {
            "box": {
             "id": "sampler-position-blake_b",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              350,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_blake_b_position"
            }
           },
           {
            "box": {
             "id": "sampler-rate-blake_b",
             "maxclass": "newobj",
             "patching_rect": [
              830,
              350,
              170,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_blake_b_rate"
            }
           },
           {
            "box": {
             "id": "sampler-rate-signal-blake_b",
             "maxclass": "newobj",
             "patching_rect": [
              1010,
              350,
              65,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "sig~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-gain-blake_b",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              385,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_blake_b_gain"
            }
           },
           {
            "box": {
             "id": "sampler-gain-line-blake_b",
             "maxclass": "newobj",
             "patching_rect": [
              830,
              385,
              70,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "line~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-left-multiply-blake_b",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              420,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-right-multiply-blake_b",
             "maxclass": "newobj",
             "patching_rect": [
              675,
              420,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-slot-fragment_0-label",
             "maxclass": "comment",
             "patching_rect": [
              1200,
              250,
              450,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "fragment-0: fixed buffer; one voice; trigger fade 5 ms"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-fragment_0",
             "maxclass": "newobj",
             "patching_rect": [
              1200,
              280,
              265,
              22
             ],
             "numinlets": 1,
             "numoutlets": 2,
             "outlettype": [
              "float",
              "bang"
             ],
             "text": "buffer~ euterpe_sampler_fragment_0 1000 2",
             "varname": "fragment_0_bounded_buffer"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-done-fragment_0",
             "maxclass": "message",
             "patching_rect": [
              1480,
              280,
              190,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "bufferdone fragment-0"
            }
           },
           {
            "box": {
             "id": "sampler-groove-fragment_0",
             "maxclass": "newobj",
             "patching_rect": [
              1200,
              315,
              245,
              22
             ],
             "numinlets": 3,
             "numoutlets": 2,
             "outlettype": [
              "signal",
              "signal"
             ],
             "text": "groove~ euterpe_sampler_fragment_0 2 @loop 0",
             "varname": "fragment_0_sampler_voice"
            }
           },
           {
            "box": {
             "id": "sampler-position-fragment_0",
             "maxclass": "newobj",
             "patching_rect": [
              1200,
              350,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_0_position"
            }
           },
           {
            "box": {
             "id": "sampler-rate-fragment_0",
             "maxclass": "newobj",
             "patching_rect": [
              1420,
              350,
              170,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_0_rate"
            }
           },
           {
            "box": {
             "id": "sampler-rate-signal-fragment_0",
             "maxclass": "newobj",
             "patching_rect": [
              1600,
              350,
              65,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "sig~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-gain-fragment_0",
             "maxclass": "newobj",
             "patching_rect": [
              1200,
              385,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_0_gain"
            }
           },
           {
            "box": {
             "id": "sampler-gain-line-fragment_0",
             "maxclass": "newobj",
             "patching_rect": [
              1420,
              385,
              70,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "line~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-left-multiply-fragment_0",
             "maxclass": "newobj",
             "patching_rect": [
              1200,
              420,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-right-multiply-fragment_0",
             "maxclass": "newobj",
             "patching_rect": [
              1265,
              420,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-slot-fragment_1-label",
             "maxclass": "comment",
             "patching_rect": [
              20,
              500,
              450,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "fragment-1: fixed buffer; one voice; trigger fade 5 ms"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-fragment_1",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              530,
              265,
              22
             ],
             "numinlets": 1,
             "numoutlets": 2,
             "outlettype": [
              "float",
              "bang"
             ],
             "text": "buffer~ euterpe_sampler_fragment_1 1000 2",
             "varname": "fragment_1_bounded_buffer"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-done-fragment_1",
             "maxclass": "message",
             "patching_rect": [
              300,
              530,
              190,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "bufferdone fragment-1"
            }
           },
           {
            "box": {
             "id": "sampler-groove-fragment_1",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              565,
              245,
              22
             ],
             "numinlets": 3,
             "numoutlets": 2,
             "outlettype": [
              "signal",
              "signal"
             ],
             "text": "groove~ euterpe_sampler_fragment_1 2 @loop 0",
             "varname": "fragment_1_sampler_voice"
            }
           },
           {
            "box": {
             "id": "sampler-position-fragment_1",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              600,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_1_position"
            }
           },
           {
            "box": {
             "id": "sampler-rate-fragment_1",
             "maxclass": "newobj",
             "patching_rect": [
              240,
              600,
              170,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_1_rate"
            }
           },
           {
            "box": {
             "id": "sampler-rate-signal-fragment_1",
             "maxclass": "newobj",
             "patching_rect": [
              420,
              600,
              65,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "sig~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-gain-fragment_1",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              635,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_1_gain"
            }
           },
           {
            "box": {
             "id": "sampler-gain-line-fragment_1",
             "maxclass": "newobj",
             "patching_rect": [
              240,
              635,
              70,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "line~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-left-multiply-fragment_1",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              670,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-right-multiply-fragment_1",
             "maxclass": "newobj",
             "patching_rect": [
              85,
              670,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-slot-fragment_2-label",
             "maxclass": "comment",
             "patching_rect": [
              610,
              500,
              450,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "fragment-2: fixed buffer; one voice; trigger fade 5 ms"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-fragment_2",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              530,
              265,
              22
             ],
             "numinlets": 1,
             "numoutlets": 2,
             "outlettype": [
              "float",
              "bang"
             ],
             "text": "buffer~ euterpe_sampler_fragment_2 1000 2",
             "varname": "fragment_2_bounded_buffer"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-done-fragment_2",
             "maxclass": "message",
             "patching_rect": [
              890,
              530,
              190,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "bufferdone fragment-2"
            }
           },
           {
            "box": {
             "id": "sampler-groove-fragment_2",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              565,
              245,
              22
             ],
             "numinlets": 3,
             "numoutlets": 2,
             "outlettype": [
              "signal",
              "signal"
             ],
             "text": "groove~ euterpe_sampler_fragment_2 2 @loop 0",
             "varname": "fragment_2_sampler_voice"
            }
           },
           {
            "box": {
             "id": "sampler-position-fragment_2",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              600,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_2_position"
            }
           },
           {
            "box": {
             "id": "sampler-rate-fragment_2",
             "maxclass": "newobj",
             "patching_rect": [
              830,
              600,
              170,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_2_rate"
            }
           },
           {
            "box": {
             "id": "sampler-rate-signal-fragment_2",
             "maxclass": "newobj",
             "patching_rect": [
              1010,
              600,
              65,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "sig~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-gain-fragment_2",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              635,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_2_gain"
            }
           },
           {
            "box": {
             "id": "sampler-gain-line-fragment_2",
             "maxclass": "newobj",
             "patching_rect": [
              830,
              635,
              70,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "line~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-left-multiply-fragment_2",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              670,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-right-multiply-fragment_2",
             "maxclass": "newobj",
             "patching_rect": [
              675,
              670,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-slot-fragment_3-label",
             "maxclass": "comment",
             "patching_rect": [
              1200,
              500,
              450,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "fragment-3: fixed buffer; one voice; trigger fade 5 ms"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-fragment_3",
             "maxclass": "newobj",
             "patching_rect": [
              1200,
              530,
              265,
              22
             ],
             "numinlets": 1,
             "numoutlets": 2,
             "outlettype": [
              "float",
              "bang"
             ],
             "text": "buffer~ euterpe_sampler_fragment_3 1000 2",
             "varname": "fragment_3_bounded_buffer"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-done-fragment_3",
             "maxclass": "message",
             "patching_rect": [
              1480,
              530,
              190,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "bufferdone fragment-3"
            }
           },
           {
            "box": {
             "id": "sampler-groove-fragment_3",
             "maxclass": "newobj",
             "patching_rect": [
              1200,
              565,
              245,
              22
             ],
             "numinlets": 3,
             "numoutlets": 2,
             "outlettype": [
              "signal",
              "signal"
             ],
             "text": "groove~ euterpe_sampler_fragment_3 2 @loop 0",
             "varname": "fragment_3_sampler_voice"
            }
           },
           {
            "box": {
             "id": "sampler-position-fragment_3",
             "maxclass": "newobj",
             "patching_rect": [
              1200,
              600,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_3_position"
            }
           },
           {
            "box": {
             "id": "sampler-rate-fragment_3",
             "maxclass": "newobj",
             "patching_rect": [
              1420,
              600,
              170,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_3_rate"
            }
           },
           {
            "box": {
             "id": "sampler-rate-signal-fragment_3",
             "maxclass": "newobj",
             "patching_rect": [
              1600,
              600,
              65,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "sig~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-gain-fragment_3",
             "maxclass": "newobj",
             "patching_rect": [
              1200,
              635,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_3_gain"
            }
           },
           {
            "box": {
             "id": "sampler-gain-line-fragment_3",
             "maxclass": "newobj",
             "patching_rect": [
              1420,
              635,
              70,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "line~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-left-multiply-fragment_3",
             "maxclass": "newobj",
             "patching_rect": [
              1200,
              670,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-right-multiply-fragment_3",
             "maxclass": "newobj",
             "patching_rect": [
              1265,
              670,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-slot-fragment_4-label",
             "maxclass": "comment",
             "patching_rect": [
              20,
              750,
              450,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "fragment-4: fixed buffer; one voice; trigger fade 5 ms"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-fragment_4",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              780,
              265,
              22
             ],
             "numinlets": 1,
             "numoutlets": 2,
             "outlettype": [
              "float",
              "bang"
             ],
             "text": "buffer~ euterpe_sampler_fragment_4 1000 2",
             "varname": "fragment_4_bounded_buffer"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-done-fragment_4",
             "maxclass": "message",
             "patching_rect": [
              300,
              780,
              190,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "bufferdone fragment-4"
            }
           },
           {
            "box": {
             "id": "sampler-groove-fragment_4",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              815,
              245,
              22
             ],
             "numinlets": 3,
             "numoutlets": 2,
             "outlettype": [
              "signal",
              "signal"
             ],
             "text": "groove~ euterpe_sampler_fragment_4 2 @loop 0",
             "varname": "fragment_4_sampler_voice"
            }
           },
           {
            "box": {
             "id": "sampler-position-fragment_4",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              850,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_4_position"
            }
           },
           {
            "box": {
             "id": "sampler-rate-fragment_4",
             "maxclass": "newobj",
             "patching_rect": [
              240,
              850,
              170,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_4_rate"
            }
           },
           {
            "box": {
             "id": "sampler-rate-signal-fragment_4",
             "maxclass": "newobj",
             "patching_rect": [
              420,
              850,
              65,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "sig~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-gain-fragment_4",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              885,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_4_gain"
            }
           },
           {
            "box": {
             "id": "sampler-gain-line-fragment_4",
             "maxclass": "newobj",
             "patching_rect": [
              240,
              885,
              70,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "line~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-left-multiply-fragment_4",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              920,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-right-multiply-fragment_4",
             "maxclass": "newobj",
             "patching_rect": [
              85,
              920,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-slot-fragment_5-label",
             "maxclass": "comment",
             "patching_rect": [
              610,
              750,
              450,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "fragment-5: fixed buffer; one voice; trigger fade 5 ms"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-fragment_5",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              780,
              265,
              22
             ],
             "numinlets": 1,
             "numoutlets": 2,
             "outlettype": [
              "float",
              "bang"
             ],
             "text": "buffer~ euterpe_sampler_fragment_5 1000 2",
             "varname": "fragment_5_bounded_buffer"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-done-fragment_5",
             "maxclass": "message",
             "patching_rect": [
              890,
              780,
              190,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "bufferdone fragment-5"
            }
           },
           {
            "box": {
             "id": "sampler-groove-fragment_5",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              815,
              245,
              22
             ],
             "numinlets": 3,
             "numoutlets": 2,
             "outlettype": [
              "signal",
              "signal"
             ],
             "text": "groove~ euterpe_sampler_fragment_5 2 @loop 0",
             "varname": "fragment_5_sampler_voice"
            }
           },
           {
            "box": {
             "id": "sampler-position-fragment_5",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              850,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_5_position"
            }
           },
           {
            "box": {
             "id": "sampler-rate-fragment_5",
             "maxclass": "newobj",
             "patching_rect": [
              830,
              850,
              170,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_5_rate"
            }
           },
           {
            "box": {
             "id": "sampler-rate-signal-fragment_5",
             "maxclass": "newobj",
             "patching_rect": [
              1010,
              850,
              65,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "sig~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-gain-fragment_5",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              885,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_fragment_5_gain"
            }
           },
           {
            "box": {
             "id": "sampler-gain-line-fragment_5",
             "maxclass": "newobj",
             "patching_rect": [
              830,
              885,
              70,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "line~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-left-multiply-fragment_5",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              920,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-right-multiply-fragment_5",
             "maxclass": "newobj",
             "patching_rect": [
              675,
              920,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-slot-choir_ah-label",
             "maxclass": "comment",
             "patching_rect": [
              1200,
              750,
              450,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "choir-ah: fixed buffer; one voice; trigger fade 5 ms"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-choir_ah",
             "maxclass": "newobj",
             "patching_rect": [
              1200,
              780,
              265,
              22
             ],
             "numinlets": 1,
             "numoutlets": 2,
             "outlettype": [
              "float",
              "bang"
             ],
             "text": "buffer~ euterpe_sampler_choir_ah 1000 2",
             "varname": "choir_ah_bounded_buffer"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-done-choir_ah",
             "maxclass": "message",
             "patching_rect": [
              1480,
              780,
              190,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "bufferdone choir-ah"
            }
           },
           {
            "box": {
             "id": "sampler-groove-choir_ah",
             "maxclass": "newobj",
             "patching_rect": [
              1200,
              815,
              245,
              22
             ],
             "numinlets": 3,
             "numoutlets": 2,
             "outlettype": [
              "signal",
              "signal"
             ],
             "text": "groove~ euterpe_sampler_choir_ah 2 @loop 0",
             "varname": "choir_ah_sampler_voice"
            }
           },
           {
            "box": {
             "id": "sampler-position-choir_ah",
             "maxclass": "newobj",
             "patching_rect": [
              1200,
              850,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_choir_ah_position"
            }
           },
           {
            "box": {
             "id": "sampler-rate-choir_ah",
             "maxclass": "newobj",
             "patching_rect": [
              1420,
              850,
              170,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_choir_ah_rate"
            }
           },
           {
            "box": {
             "id": "sampler-rate-signal-choir_ah",
             "maxclass": "newobj",
             "patching_rect": [
              1600,
              850,
              65,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "sig~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-gain-choir_ah",
             "maxclass": "newobj",
             "patching_rect": [
              1200,
              885,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_choir_ah_gain"
            }
           },
           {
            "box": {
             "id": "sampler-gain-line-choir_ah",
             "maxclass": "newobj",
             "patching_rect": [
              1420,
              885,
              70,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "line~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-left-multiply-choir_ah",
             "maxclass": "newobj",
             "patching_rect": [
              1200,
              920,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-right-multiply-choir_ah",
             "maxclass": "newobj",
             "patching_rect": [
              1265,
              920,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-slot-choir_ee-label",
             "maxclass": "comment",
             "patching_rect": [
              20,
              1000,
              450,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "choir-ee: fixed buffer; one voice; trigger fade 5 ms"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-choir_ee",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              1030,
              265,
              22
             ],
             "numinlets": 1,
             "numoutlets": 2,
             "outlettype": [
              "float",
              "bang"
             ],
             "text": "buffer~ euterpe_sampler_choir_ee 1000 2",
             "varname": "choir_ee_bounded_buffer"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-done-choir_ee",
             "maxclass": "message",
             "patching_rect": [
              300,
              1030,
              190,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "bufferdone choir-ee"
            }
           },
           {
            "box": {
             "id": "sampler-groove-choir_ee",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              1065,
              245,
              22
             ],
             "numinlets": 3,
             "numoutlets": 2,
             "outlettype": [
              "signal",
              "signal"
             ],
             "text": "groove~ euterpe_sampler_choir_ee 2 @loop 0",
             "varname": "choir_ee_sampler_voice"
            }
           },
           {
            "box": {
             "id": "sampler-position-choir_ee",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              1100,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_choir_ee_position"
            }
           },
           {
            "box": {
             "id": "sampler-rate-choir_ee",
             "maxclass": "newobj",
             "patching_rect": [
              240,
              1100,
              170,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_choir_ee_rate"
            }
           },
           {
            "box": {
             "id": "sampler-rate-signal-choir_ee",
             "maxclass": "newobj",
             "patching_rect": [
              420,
              1100,
              65,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "sig~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-gain-choir_ee",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              1135,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_choir_ee_gain"
            }
           },
           {
            "box": {
             "id": "sampler-gain-line-choir_ee",
             "maxclass": "newobj",
             "patching_rect": [
              240,
              1135,
              70,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "line~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-left-multiply-choir_ee",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              1170,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-right-multiply-choir_ee",
             "maxclass": "newobj",
             "patching_rect": [
              85,
              1170,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-slot-choir_oo-label",
             "maxclass": "comment",
             "patching_rect": [
              610,
              1000,
              450,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "choir-oo: fixed buffer; one voice; trigger fade 5 ms"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-choir_oo",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              1030,
              265,
              22
             ],
             "numinlets": 1,
             "numoutlets": 2,
             "outlettype": [
              "float",
              "bang"
             ],
             "text": "buffer~ euterpe_sampler_choir_oo 1000 2",
             "varname": "choir_oo_bounded_buffer"
            }
           },
           {
            "box": {
             "id": "sampler-buffer-done-choir_oo",
             "maxclass": "message",
             "patching_rect": [
              890,
              1030,
              190,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "bufferdone choir-oo"
            }
           },
           {
            "box": {
             "id": "sampler-groove-choir_oo",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              1065,
              245,
              22
             ],
             "numinlets": 3,
             "numoutlets": 2,
             "outlettype": [
              "signal",
              "signal"
             ],
             "text": "groove~ euterpe_sampler_choir_oo 2 @loop 0",
             "varname": "choir_oo_sampler_voice"
            }
           },
           {
            "box": {
             "id": "sampler-position-choir_oo",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              1100,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_choir_oo_position"
            }
           },
           {
            "box": {
             "id": "sampler-rate-choir_oo",
             "maxclass": "newobj",
             "patching_rect": [
              830,
              1100,
              170,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_choir_oo_rate"
            }
           },
           {
            "box": {
             "id": "sampler-rate-signal-choir_oo",
             "maxclass": "newobj",
             "patching_rect": [
              1010,
              1100,
              65,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "sig~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-gain-choir_oo",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              1135,
              205,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_choir_oo_gain"
            }
           },
           {
            "box": {
             "id": "sampler-gain-line-choir_oo",
             "maxclass": "newobj",
             "patching_rect": [
              830,
              1135,
              70,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "line~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-left-multiply-choir_oo",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              1170,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-right-multiply-choir_oo",
             "maxclass": "newobj",
             "patching_rect": [
              675,
              1170,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-left-sum-1",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              250,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-right-sum-1",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              285,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-left-sum-2",
             "maxclass": "newobj",
             "patching_rect": [
              520,
              325,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-right-sum-2",
             "maxclass": "newobj",
             "patching_rect": [
              520,
              360,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-left-sum-3",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              325,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-right-sum-3",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              360,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-left-sum-4",
             "maxclass": "newobj",
             "patching_rect": [
              520,
              400,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-right-sum-4",
             "maxclass": "newobj",
             "patching_rect": [
              520,
              435,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-left-sum-5",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              400,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-right-sum-5",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              435,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-left-sum-6",
             "maxclass": "newobj",
             "patching_rect": [
              520,
              475,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-right-sum-6",
             "maxclass": "newobj",
             "patching_rect": [
              520,
              510,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-left-sum-7",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              475,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-right-sum-7",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              510,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-left-sum-8",
             "maxclass": "newobj",
             "patching_rect": [
              520,
              550,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-right-sum-8",
             "maxclass": "newobj",
             "patching_rect": [
              520,
              585,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-left-sum-9",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              550,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-right-sum-9",
             "maxclass": "newobj",
             "patching_rect": [
              610,
              585,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-left-sum-10",
             "maxclass": "newobj",
             "patching_rect": [
              520,
              625,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-right-sum-10",
             "maxclass": "newobj",
             "patching_rect": [
              520,
              660,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "+~"
            }
           },
           {
            "box": {
             "id": "sampler-master-gate-receive",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              1180,
              230,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              ""
             ],
             "text": "r euterpe_sampler_master_gain"
            }
           },
           {
            "box": {
             "id": "sampler-master-gate-line",
             "maxclass": "newobj",
             "patching_rect": [
              260,
              1180,
              70,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "line~ 0."
            }
           },
           {
            "box": {
             "id": "sampler-master-left-multiply",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              1220,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-master-right-multiply",
             "maxclass": "newobj",
             "patching_rect": [
              90,
              1220,
              45,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~"
            }
           },
           {
            "box": {
             "id": "sampler-output-scale-left",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              1245,
              85,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~ 0.090909"
            }
           },
           {
            "box": {
             "id": "sampler-output-scale-right",
             "maxclass": "newobj",
             "patching_rect": [
              90,
              1245,
              85,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "*~ 0.090909"
            }
           },
           {
            "box": {
             "id": "sampler-output-limit-left",
             "maxclass": "newobj",
             "patching_rect": [
              20,
              1280,
              85,
              22
             ],
             "numinlets": 3,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "clip~ -1. 1."
            }
           },
           {
            "box": {
             "id": "sampler-output-limit-right",
             "maxclass": "newobj",
             "patching_rect": [
              90,
              1280,
              85,
              22
             ],
             "numinlets": 3,
             "numoutlets": 1,
             "outlettype": [
              "signal"
             ],
             "text": "clip~ -1. 1."
            }
           },
           {
            "box": {
             "id": "sampler-audio-left-outlet",
             "maxclass": "outlet",
             "patching_rect": [
              20,
              1320,
              45,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "comment": "signal",
             "index": 1
            }
           },
           {
            "box": {
             "id": "sampler-audio-right-outlet",
             "maxclass": "outlet",
             "patching_rect": [
              90,
              1320,
              45,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "comment": "signal",
             "index": 2
            }
           },
           {
            "box": {
             "id": "sampler-output-left-meter",
             "maxclass": "meter~",
             "patching_rect": [
              250,
              1280,
              65,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              "float"
             ]
            }
           },
           {
            "box": {
             "id": "sampler-output-left-meter-label",
             "maxclass": "comment",
             "patching_rect": [
              250,
              1304,
              170,
              20
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "SLICES LEFT (post-limit)"
            }
           },
           {
            "box": {
             "id": "sampler-output-right-meter",
             "maxclass": "meter~",
             "patching_rect": [
              430,
              1280,
              65,
              22
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              "float"
             ]
            }
           },
           {
            "box": {
             "id": "sampler-output-right-meter-label",
             "maxclass": "comment",
             "patching_rect": [
              430,
              1304,
              170,
              20
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "SLICES RIGHT (post-limit)"
            }
           },
           {
            "box": {
             "id": "sampler-peak-read-reset",
             "maxclass": "button",
             "patching_rect": [
              620,
              1280,
              24,
              24
             ],
             "numinlets": 1,
             "numoutlets": 1,
             "outlettype": [
              "bang"
             ]
            }
           },
           {
            "box": {
             "id": "sampler-peak-read-reset-label",
             "maxclass": "comment",
             "patching_rect": [
              650,
              1280,
              250,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "READ / RESET SLICES PEAK (L/R)"
            }
           },
           {
            "box": {
             "id": "sampler-output-peak-left",
             "maxclass": "newobj",
             "patching_rect": [
              920,
              1280,
              90,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "float"
             ],
             "text": "peakamp~ 0"
            }
           },
           {
            "box": {
             "id": "sampler-output-peak-print-left",
             "maxclass": "newobj",
             "patching_rect": [
              920,
              1320,
              230,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "print euterpe-slices-peak-left"
            }
           },
           {
            "box": {
             "id": "sampler-output-peak-right",
             "maxclass": "newobj",
             "patching_rect": [
              1110,
              1280,
              90,
              22
             ],
             "numinlets": 2,
             "numoutlets": 1,
             "outlettype": [
              "float"
             ],
             "text": "peakamp~ 0"
            }
           },
           {
            "box": {
             "id": "sampler-output-peak-print-right",
             "maxclass": "newobj",
             "patching_rect": [
              1110,
              1320,
              230,
              22
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "print euterpe-slices-peak-right"
            }
           },
           {
            "box": {
             "id": "sampler-contract",
             "maxclass": "comment",
             "patching_rect": [
              20,
              1360,
              1680,
              35
             ],
             "numinlets": 1,
             "numoutlets": 0,
             "text": "Fixed 11-slot sampler; bounded file bytes/duration, one voice per slot, 5 ms slice fades. Output is master/alloff gated, normalized for 11 simultaneous slots, then hard-limited before BlackHole 5–6.",
             "linecount": 2
            }
           }
          ],
          "lines": [
           {
            "patchline": {
             "source": [
              "sampler-load-input",
              0
             ],
             "destination": [
              "sampler-load-inlet-prepend",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-slice-input",
              0
             ],
             "destination": [
              "sampler-slice-inlet-prepend",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-master-input",
              0
             ],
             "destination": [
              "sampler-master-inlet-prepend",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-alloff-input",
              0
             ],
             "destination": [
              "sampler-alloff-inlet-prepend",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-status-input",
              0
             ],
             "destination": [
              "sampler-status-inlet-prepend",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-load-inlet-prepend",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-slice-inlet-prepend",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-master-inlet-prepend",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-alloff-inlet-prepend",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-status-inlet-prepend",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-load-patch-path",
              0
             ],
             "destination": [
              "sampler-thispatcher",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-thispatcher",
              1
             ],
             "destination": [
              "sampler-path-prepend",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-path-prepend",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-control",
              0
             ],
             "destination": [
              "sampler-ack-address",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-ack-address",
              0
             ],
             "destination": [
              "sampler-ack-sender",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-blake_a",
              1
             ],
             "destination": [
              "sampler-buffer-done-blake_a",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-done-blake_a",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-position-blake_a",
              0
             ],
             "destination": [
              "sampler-groove-blake_a",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-blake_a",
              0
             ],
             "destination": [
              "sampler-rate-signal-blake_a",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-signal-blake_a",
              0
             ],
             "destination": [
              "sampler-groove-blake_a",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-blake_a",
              0
             ],
             "destination": [
              "sampler-gain-line-blake_a",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-blake_a",
              0
             ],
             "destination": [
              "sampler-left-multiply-blake_a",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-blake_a",
              1
             ],
             "destination": [
              "sampler-right-multiply-blake_a",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-blake_a",
              0
             ],
             "destination": [
              "sampler-left-multiply-blake_a",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-blake_a",
              0
             ],
             "destination": [
              "sampler-right-multiply-blake_a",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-blake_b",
              1
             ],
             "destination": [
              "sampler-buffer-done-blake_b",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-done-blake_b",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-position-blake_b",
              0
             ],
             "destination": [
              "sampler-groove-blake_b",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-blake_b",
              0
             ],
             "destination": [
              "sampler-rate-signal-blake_b",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-signal-blake_b",
              0
             ],
             "destination": [
              "sampler-groove-blake_b",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-blake_b",
              0
             ],
             "destination": [
              "sampler-gain-line-blake_b",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-blake_b",
              0
             ],
             "destination": [
              "sampler-left-multiply-blake_b",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-blake_b",
              1
             ],
             "destination": [
              "sampler-right-multiply-blake_b",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-blake_b",
              0
             ],
             "destination": [
              "sampler-left-multiply-blake_b",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-blake_b",
              0
             ],
             "destination": [
              "sampler-right-multiply-blake_b",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-fragment_0",
              1
             ],
             "destination": [
              "sampler-buffer-done-fragment_0",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-done-fragment_0",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-position-fragment_0",
              0
             ],
             "destination": [
              "sampler-groove-fragment_0",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-fragment_0",
              0
             ],
             "destination": [
              "sampler-rate-signal-fragment_0",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-signal-fragment_0",
              0
             ],
             "destination": [
              "sampler-groove-fragment_0",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-fragment_0",
              0
             ],
             "destination": [
              "sampler-gain-line-fragment_0",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-fragment_0",
              0
             ],
             "destination": [
              "sampler-left-multiply-fragment_0",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-fragment_0",
              1
             ],
             "destination": [
              "sampler-right-multiply-fragment_0",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-fragment_0",
              0
             ],
             "destination": [
              "sampler-left-multiply-fragment_0",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-fragment_0",
              0
             ],
             "destination": [
              "sampler-right-multiply-fragment_0",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-fragment_1",
              1
             ],
             "destination": [
              "sampler-buffer-done-fragment_1",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-done-fragment_1",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-position-fragment_1",
              0
             ],
             "destination": [
              "sampler-groove-fragment_1",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-fragment_1",
              0
             ],
             "destination": [
              "sampler-rate-signal-fragment_1",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-signal-fragment_1",
              0
             ],
             "destination": [
              "sampler-groove-fragment_1",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-fragment_1",
              0
             ],
             "destination": [
              "sampler-gain-line-fragment_1",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-fragment_1",
              0
             ],
             "destination": [
              "sampler-left-multiply-fragment_1",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-fragment_1",
              1
             ],
             "destination": [
              "sampler-right-multiply-fragment_1",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-fragment_1",
              0
             ],
             "destination": [
              "sampler-left-multiply-fragment_1",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-fragment_1",
              0
             ],
             "destination": [
              "sampler-right-multiply-fragment_1",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-fragment_2",
              1
             ],
             "destination": [
              "sampler-buffer-done-fragment_2",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-done-fragment_2",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-position-fragment_2",
              0
             ],
             "destination": [
              "sampler-groove-fragment_2",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-fragment_2",
              0
             ],
             "destination": [
              "sampler-rate-signal-fragment_2",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-signal-fragment_2",
              0
             ],
             "destination": [
              "sampler-groove-fragment_2",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-fragment_2",
              0
             ],
             "destination": [
              "sampler-gain-line-fragment_2",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-fragment_2",
              0
             ],
             "destination": [
              "sampler-left-multiply-fragment_2",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-fragment_2",
              1
             ],
             "destination": [
              "sampler-right-multiply-fragment_2",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-fragment_2",
              0
             ],
             "destination": [
              "sampler-left-multiply-fragment_2",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-fragment_2",
              0
             ],
             "destination": [
              "sampler-right-multiply-fragment_2",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-fragment_3",
              1
             ],
             "destination": [
              "sampler-buffer-done-fragment_3",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-done-fragment_3",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-position-fragment_3",
              0
             ],
             "destination": [
              "sampler-groove-fragment_3",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-fragment_3",
              0
             ],
             "destination": [
              "sampler-rate-signal-fragment_3",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-signal-fragment_3",
              0
             ],
             "destination": [
              "sampler-groove-fragment_3",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-fragment_3",
              0
             ],
             "destination": [
              "sampler-gain-line-fragment_3",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-fragment_3",
              0
             ],
             "destination": [
              "sampler-left-multiply-fragment_3",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-fragment_3",
              1
             ],
             "destination": [
              "sampler-right-multiply-fragment_3",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-fragment_3",
              0
             ],
             "destination": [
              "sampler-left-multiply-fragment_3",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-fragment_3",
              0
             ],
             "destination": [
              "sampler-right-multiply-fragment_3",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-fragment_4",
              1
             ],
             "destination": [
              "sampler-buffer-done-fragment_4",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-done-fragment_4",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-position-fragment_4",
              0
             ],
             "destination": [
              "sampler-groove-fragment_4",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-fragment_4",
              0
             ],
             "destination": [
              "sampler-rate-signal-fragment_4",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-signal-fragment_4",
              0
             ],
             "destination": [
              "sampler-groove-fragment_4",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-fragment_4",
              0
             ],
             "destination": [
              "sampler-gain-line-fragment_4",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-fragment_4",
              0
             ],
             "destination": [
              "sampler-left-multiply-fragment_4",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-fragment_4",
              1
             ],
             "destination": [
              "sampler-right-multiply-fragment_4",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-fragment_4",
              0
             ],
             "destination": [
              "sampler-left-multiply-fragment_4",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-fragment_4",
              0
             ],
             "destination": [
              "sampler-right-multiply-fragment_4",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-fragment_5",
              1
             ],
             "destination": [
              "sampler-buffer-done-fragment_5",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-done-fragment_5",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-position-fragment_5",
              0
             ],
             "destination": [
              "sampler-groove-fragment_5",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-fragment_5",
              0
             ],
             "destination": [
              "sampler-rate-signal-fragment_5",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-signal-fragment_5",
              0
             ],
             "destination": [
              "sampler-groove-fragment_5",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-fragment_5",
              0
             ],
             "destination": [
              "sampler-gain-line-fragment_5",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-fragment_5",
              0
             ],
             "destination": [
              "sampler-left-multiply-fragment_5",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-fragment_5",
              1
             ],
             "destination": [
              "sampler-right-multiply-fragment_5",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-fragment_5",
              0
             ],
             "destination": [
              "sampler-left-multiply-fragment_5",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-fragment_5",
              0
             ],
             "destination": [
              "sampler-right-multiply-fragment_5",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-choir_ah",
              1
             ],
             "destination": [
              "sampler-buffer-done-choir_ah",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-done-choir_ah",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-position-choir_ah",
              0
             ],
             "destination": [
              "sampler-groove-choir_ah",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-choir_ah",
              0
             ],
             "destination": [
              "sampler-rate-signal-choir_ah",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-signal-choir_ah",
              0
             ],
             "destination": [
              "sampler-groove-choir_ah",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-choir_ah",
              0
             ],
             "destination": [
              "sampler-gain-line-choir_ah",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-choir_ah",
              0
             ],
             "destination": [
              "sampler-left-multiply-choir_ah",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-choir_ah",
              1
             ],
             "destination": [
              "sampler-right-multiply-choir_ah",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-choir_ah",
              0
             ],
             "destination": [
              "sampler-left-multiply-choir_ah",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-choir_ah",
              0
             ],
             "destination": [
              "sampler-right-multiply-choir_ah",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-choir_ee",
              1
             ],
             "destination": [
              "sampler-buffer-done-choir_ee",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-done-choir_ee",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-position-choir_ee",
              0
             ],
             "destination": [
              "sampler-groove-choir_ee",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-choir_ee",
              0
             ],
             "destination": [
              "sampler-rate-signal-choir_ee",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-signal-choir_ee",
              0
             ],
             "destination": [
              "sampler-groove-choir_ee",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-choir_ee",
              0
             ],
             "destination": [
              "sampler-gain-line-choir_ee",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-choir_ee",
              0
             ],
             "destination": [
              "sampler-left-multiply-choir_ee",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-choir_ee",
              1
             ],
             "destination": [
              "sampler-right-multiply-choir_ee",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-choir_ee",
              0
             ],
             "destination": [
              "sampler-left-multiply-choir_ee",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-choir_ee",
              0
             ],
             "destination": [
              "sampler-right-multiply-choir_ee",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-choir_oo",
              1
             ],
             "destination": [
              "sampler-buffer-done-choir_oo",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-buffer-done-choir_oo",
              0
             ],
             "destination": [
              "sampler-control",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-position-choir_oo",
              0
             ],
             "destination": [
              "sampler-groove-choir_oo",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-choir_oo",
              0
             ],
             "destination": [
              "sampler-rate-signal-choir_oo",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-rate-signal-choir_oo",
              0
             ],
             "destination": [
              "sampler-groove-choir_oo",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-choir_oo",
              0
             ],
             "destination": [
              "sampler-gain-line-choir_oo",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-choir_oo",
              0
             ],
             "destination": [
              "sampler-left-multiply-choir_oo",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-groove-choir_oo",
              1
             ],
             "destination": [
              "sampler-right-multiply-choir_oo",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-choir_oo",
              0
             ],
             "destination": [
              "sampler-left-multiply-choir_oo",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-gain-line-choir_oo",
              0
             ],
             "destination": [
              "sampler-right-multiply-choir_oo",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-multiply-blake_a",
              0
             ],
             "destination": [
              "sampler-left-sum-1",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-multiply-blake_b",
              0
             ],
             "destination": [
              "sampler-left-sum-1",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-multiply-blake_a",
              0
             ],
             "destination": [
              "sampler-right-sum-1",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-multiply-blake_b",
              0
             ],
             "destination": [
              "sampler-right-sum-1",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-sum-1",
              0
             ],
             "destination": [
              "sampler-left-sum-2",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-multiply-fragment_0",
              0
             ],
             "destination": [
              "sampler-left-sum-2",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-sum-1",
              0
             ],
             "destination": [
              "sampler-right-sum-2",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-multiply-fragment_0",
              0
             ],
             "destination": [
              "sampler-right-sum-2",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-sum-2",
              0
             ],
             "destination": [
              "sampler-left-sum-3",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-multiply-fragment_1",
              0
             ],
             "destination": [
              "sampler-left-sum-3",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-sum-2",
              0
             ],
             "destination": [
              "sampler-right-sum-3",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-multiply-fragment_1",
              0
             ],
             "destination": [
              "sampler-right-sum-3",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-sum-3",
              0
             ],
             "destination": [
              "sampler-left-sum-4",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-multiply-fragment_2",
              0
             ],
             "destination": [
              "sampler-left-sum-4",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-sum-3",
              0
             ],
             "destination": [
              "sampler-right-sum-4",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-multiply-fragment_2",
              0
             ],
             "destination": [
              "sampler-right-sum-4",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-sum-4",
              0
             ],
             "destination": [
              "sampler-left-sum-5",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-multiply-fragment_3",
              0
             ],
             "destination": [
              "sampler-left-sum-5",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-sum-4",
              0
             ],
             "destination": [
              "sampler-right-sum-5",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-multiply-fragment_3",
              0
             ],
             "destination": [
              "sampler-right-sum-5",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-sum-5",
              0
             ],
             "destination": [
              "sampler-left-sum-6",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-multiply-fragment_4",
              0
             ],
             "destination": [
              "sampler-left-sum-6",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-sum-5",
              0
             ],
             "destination": [
              "sampler-right-sum-6",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-multiply-fragment_4",
              0
             ],
             "destination": [
              "sampler-right-sum-6",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-sum-6",
              0
             ],
             "destination": [
              "sampler-left-sum-7",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-multiply-fragment_5",
              0
             ],
             "destination": [
              "sampler-left-sum-7",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-sum-6",
              0
             ],
             "destination": [
              "sampler-right-sum-7",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-multiply-fragment_5",
              0
             ],
             "destination": [
              "sampler-right-sum-7",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-sum-7",
              0
             ],
             "destination": [
              "sampler-left-sum-8",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-multiply-choir_ah",
              0
             ],
             "destination": [
              "sampler-left-sum-8",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-sum-7",
              0
             ],
             "destination": [
              "sampler-right-sum-8",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-multiply-choir_ah",
              0
             ],
             "destination": [
              "sampler-right-sum-8",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-sum-8",
              0
             ],
             "destination": [
              "sampler-left-sum-9",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-multiply-choir_ee",
              0
             ],
             "destination": [
              "sampler-left-sum-9",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-sum-8",
              0
             ],
             "destination": [
              "sampler-right-sum-9",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-multiply-choir_ee",
              0
             ],
             "destination": [
              "sampler-right-sum-9",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-sum-9",
              0
             ],
             "destination": [
              "sampler-left-sum-10",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-multiply-choir_oo",
              0
             ],
             "destination": [
              "sampler-left-sum-10",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-sum-9",
              0
             ],
             "destination": [
              "sampler-right-sum-10",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-multiply-choir_oo",
              0
             ],
             "destination": [
              "sampler-right-sum-10",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-master-gate-receive",
              0
             ],
             "destination": [
              "sampler-master-gate-line",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-left-sum-10",
              0
             ],
             "destination": [
              "sampler-master-left-multiply",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-right-sum-10",
              0
             ],
             "destination": [
              "sampler-master-right-multiply",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-master-gate-line",
              0
             ],
             "destination": [
              "sampler-master-left-multiply",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-master-gate-line",
              0
             ],
             "destination": [
              "sampler-master-right-multiply",
              1
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-master-left-multiply",
              0
             ],
             "destination": [
              "sampler-output-scale-left",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-master-right-multiply",
              0
             ],
             "destination": [
              "sampler-output-scale-right",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-output-scale-left",
              0
             ],
             "destination": [
              "sampler-output-limit-left",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-output-scale-right",
              0
             ],
             "destination": [
              "sampler-output-limit-right",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-output-limit-left",
              0
             ],
             "destination": [
              "sampler-audio-left-outlet",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-output-limit-right",
              0
             ],
             "destination": [
              "sampler-audio-right-outlet",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-output-limit-left",
              0
             ],
             "destination": [
              "sampler-output-left-meter",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-output-limit-right",
              0
             ],
             "destination": [
              "sampler-output-right-meter",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-output-limit-left",
              0
             ],
             "destination": [
              "sampler-output-peak-left",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-peak-read-reset",
              0
             ],
             "destination": [
              "sampler-output-peak-left",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-output-peak-left",
              0
             ],
             "destination": [
              "sampler-output-peak-print-left",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-output-limit-right",
              0
             ],
             "destination": [
              "sampler-output-peak-right",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-peak-read-reset",
              0
             ],
             "destination": [
              "sampler-output-peak-right",
              0
             ]
            }
           },
           {
            "patchline": {
             "source": [
              "sampler-output-peak-right",
              0
             ],
             "destination": [
              "sampler-output-peak-print-right",
              0
             ]
            }
           }
          ]
         }
        }
       },
       {
        "box": {
         "id": "sampler-left-outlet",
         "maxclass": "outlet",
         "patching_rect": [
          1620,
          1790,
          45,
          22
         ],
         "numinlets": 1,
         "numoutlets": 0,
         "comment": "",
         "index": 3
        }
       },
       {
        "box": {
         "id": "sampler-right-outlet",
         "maxclass": "outlet",
         "patching_rect": [
          1690,
          1790,
          45,
          22
         ],
         "numinlets": 1,
         "numoutlets": 0,
         "comment": "",
         "index": 4
        }
       }
      ],
      "lines": [
       {
        "patchline": {
         "source": [
          "iac-toggle",
          0
         ],
         "destination": [
          "iac-toggle-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "iac-toggle-order",
          1
         ],
         "destination": [
          "iac-close-select",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "iac-toggle-order",
          0
         ],
         "destination": [
          "iac-master-gate",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "iac-close-select",
          0
         ],
         "destination": [
          "release-all",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "iac-close-on-load",
          0
         ],
         "destination": [
          "iac-master-gate",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-7",
          0
         ],
         "destination": [
          "iac-toggle",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-in",
          0
         ],
         "destination": [
          "feature-loudness-clip",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-clip",
          0
         ],
         "destination": [
          "feature-loudness-scale",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-scale",
          0
         ],
         "destination": [
          "feature-loudness-target-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-target-order",
          1
         ],
         "destination": [
          "feature-loudness-slew-ms",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-slew-ms",
          0
         ],
         "destination": [
          "feature-loudness-target-time",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-target-order",
          0
         ],
         "destination": [
          "feature-loudness-target-time",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-target-time",
          0
         ],
         "destination": [
          "feature-loudness-line",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-line",
          0
         ],
         "destination": [
          "feature-loudness-int",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-int",
          0
         ],
         "destination": [
          "feature-loudness-change",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-change",
          0
         ],
         "destination": [
          "feature-loudness-speedlim",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-speedlim",
          0
         ],
         "destination": [
          "feature-loudness-cc-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-cc-prepend",
          0
         ],
         "destination": [
          "feature-loudness-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-in",
          0
         ],
         "destination": [
          "feature-brightness-clip",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-clip",
          0
         ],
         "destination": [
          "feature-brightness-scale",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-scale",
          0
         ],
         "destination": [
          "feature-brightness-target-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-target-order",
          1
         ],
         "destination": [
          "feature-brightness-slew-ms",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-slew-ms",
          0
         ],
         "destination": [
          "feature-brightness-target-time",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-target-order",
          0
         ],
         "destination": [
          "feature-brightness-target-time",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-target-time",
          0
         ],
         "destination": [
          "feature-brightness-line",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-line",
          0
         ],
         "destination": [
          "feature-brightness-int",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-int",
          0
         ],
         "destination": [
          "feature-brightness-change",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-change",
          0
         ],
         "destination": [
          "feature-brightness-speedlim",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-speedlim",
          0
         ],
         "destination": [
          "feature-brightness-cc-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-cc-prepend",
          0
         ],
         "destination": [
          "feature-brightness-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-in",
          0
         ],
         "destination": [
          "feature-density-clip",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-clip",
          0
         ],
         "destination": [
          "feature-density-scale",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-scale",
          0
         ],
         "destination": [
          "feature-density-target-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-target-order",
          1
         ],
         "destination": [
          "feature-density-slew-ms",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-slew-ms",
          0
         ],
         "destination": [
          "feature-density-target-time",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-target-order",
          0
         ],
         "destination": [
          "feature-density-target-time",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-target-time",
          0
         ],
         "destination": [
          "feature-density-line",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-line",
          0
         ],
         "destination": [
          "feature-density-int",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-int",
          0
         ],
         "destination": [
          "feature-density-change",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-change",
          0
         ],
         "destination": [
          "feature-density-speedlim",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-speedlim",
          0
         ],
         "destination": [
          "feature-density-cc-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-cc-prepend",
          0
         ],
         "destination": [
          "feature-density-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-in",
          0
         ],
         "destination": [
          "feature-onset-clip",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-clip",
          0
         ],
         "destination": [
          "feature-onset-scale",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-scale",
          0
         ],
         "destination": [
          "feature-onset-target-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-target-order",
          1
         ],
         "destination": [
          "feature-onset-slew-ms",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-slew-ms",
          0
         ],
         "destination": [
          "feature-onset-target-time",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-target-order",
          0
         ],
         "destination": [
          "feature-onset-target-time",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-target-time",
          0
         ],
         "destination": [
          "feature-onset-line",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-line",
          0
         ],
         "destination": [
          "feature-onset-int",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-int",
          0
         ],
         "destination": [
          "feature-onset-change",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-change",
          0
         ],
         "destination": [
          "feature-onset-speedlim",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-speedlim",
          0
         ],
         "destination": [
          "feature-onset-cc-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-cc-prepend",
          0
         ],
         "destination": [
          "feature-onset-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-in",
          0
         ],
         "destination": [
          "feature-salience-clip",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-clip",
          0
         ],
         "destination": [
          "feature-salience-scale",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-scale",
          0
         ],
         "destination": [
          "feature-salience-target-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-target-order",
          1
         ],
         "destination": [
          "feature-salience-slew-ms",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-slew-ms",
          0
         ],
         "destination": [
          "feature-salience-target-time",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-target-order",
          0
         ],
         "destination": [
          "feature-salience-target-time",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-target-time",
          0
         ],
         "destination": [
          "feature-salience-line",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-line",
          0
         ],
         "destination": [
          "feature-salience-int",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-int",
          0
         ],
         "destination": [
          "feature-salience-change",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-change",
          0
         ],
         "destination": [
          "feature-salience-speedlim",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-speedlim",
          0
         ],
         "destination": [
          "feature-salience-cc-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-cc-prepend",
          0
         ],
         "destination": [
          "feature-salience-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "normal-cc-open-on-load",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "normal-cc-output-gate",
          0
         ],
         "destination": [
          "iac-master-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-receiver",
          0
         ],
         "destination": [
          "score-address-route",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-address-route",
          0
         ],
         "destination": [
          "score-note-channel-route",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-note-channel-route",
          0
         ],
         "destination": [
          "note-1-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-1-unpack",
          1
         ],
         "destination": [
          "note-1-range-expr",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-1-unpack",
          1
         ],
         "destination": [
          "note-1-pack",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-1-unpack",
          0
         ],
         "destination": [
          "note-1-validation-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-1-validation-order",
          1
         ],
         "destination": [
          "note-1-range-expr",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-1-range-expr",
          0
         ],
         "destination": [
          "note-1-validation-gate",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-1-validation-order",
          0
         ],
         "destination": [
          "note-1-pack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-1-pack",
          0
         ],
         "destination": [
          "note-1-validation-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-1-validation-gate",
          0
         ],
         "destination": [
          "note-1-channel-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-1-channel-prepend",
          0
         ],
         "destination": [
          "note-1-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-1-type-prepend",
          0
         ],
         "destination": [
          "iac-master-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-note-channel-route",
          1
         ],
         "destination": [
          "note-2-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-2-unpack",
          1
         ],
         "destination": [
          "note-2-range-expr",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-2-unpack",
          1
         ],
         "destination": [
          "note-2-pack",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-2-unpack",
          0
         ],
         "destination": [
          "note-2-validation-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-2-validation-order",
          1
         ],
         "destination": [
          "note-2-range-expr",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-2-range-expr",
          0
         ],
         "destination": [
          "note-2-validation-gate",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-2-validation-order",
          0
         ],
         "destination": [
          "note-2-pack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-2-pack",
          0
         ],
         "destination": [
          "note-2-validation-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-2-validation-gate",
          0
         ],
         "destination": [
          "note-2-channel-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-2-channel-prepend",
          0
         ],
         "destination": [
          "note-2-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-2-type-prepend",
          0
         ],
         "destination": [
          "iac-master-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-note-channel-route",
          2
         ],
         "destination": [
          "note-3-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-3-unpack",
          1
         ],
         "destination": [
          "note-3-range-expr",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-3-unpack",
          1
         ],
         "destination": [
          "note-3-pack",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-3-unpack",
          0
         ],
         "destination": [
          "note-3-validation-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-3-validation-order",
          1
         ],
         "destination": [
          "note-3-range-expr",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-3-range-expr",
          0
         ],
         "destination": [
          "note-3-validation-gate",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-3-validation-order",
          0
         ],
         "destination": [
          "note-3-pack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-3-pack",
          0
         ],
         "destination": [
          "note-3-validation-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-3-validation-gate",
          0
         ],
         "destination": [
          "note-3-channel-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-3-channel-prepend",
          0
         ],
         "destination": [
          "note-3-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-3-type-prepend",
          0
         ],
         "destination": [
          "iac-master-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-note-channel-route",
          3
         ],
         "destination": [
          "note-4-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-4-unpack",
          1
         ],
         "destination": [
          "note-4-range-expr",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-4-unpack",
          1
         ],
         "destination": [
          "note-4-pack",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-4-unpack",
          0
         ],
         "destination": [
          "note-4-validation-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-4-validation-order",
          1
         ],
         "destination": [
          "note-4-range-expr",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-4-range-expr",
          0
         ],
         "destination": [
          "note-4-validation-gate",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-4-validation-order",
          0
         ],
         "destination": [
          "note-4-pack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-4-pack",
          0
         ],
         "destination": [
          "note-4-validation-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-4-validation-gate",
          0
         ],
         "destination": [
          "note-4-channel-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-4-channel-prepend",
          0
         ],
         "destination": [
          "note-4-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-4-type-prepend",
          0
         ],
         "destination": [
          "iac-master-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-note-channel-route",
          4
         ],
         "destination": [
          "note-5-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-5-unpack",
          1
         ],
         "destination": [
          "note-5-range-expr",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-5-unpack",
          1
         ],
         "destination": [
          "note-5-pack",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-5-unpack",
          0
         ],
         "destination": [
          "note-5-validation-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-5-validation-order",
          1
         ],
         "destination": [
          "note-5-range-expr",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-5-range-expr",
          0
         ],
         "destination": [
          "note-5-validation-gate",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-5-validation-order",
          0
         ],
         "destination": [
          "note-5-pack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-5-pack",
          0
         ],
         "destination": [
          "note-5-validation-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-5-validation-gate",
          0
         ],
         "destination": [
          "note-5-channel-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-5-channel-prepend",
          0
         ],
         "destination": [
          "note-5-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-5-type-prepend",
          0
         ],
         "destination": [
          "iac-master-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-note-channel-route",
          5
         ],
         "destination": [
          "note-6-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-6-unpack",
          1
         ],
         "destination": [
          "note-6-range-expr",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-6-unpack",
          1
         ],
         "destination": [
          "note-6-pack",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-6-unpack",
          0
         ],
         "destination": [
          "note-6-validation-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-6-validation-order",
          1
         ],
         "destination": [
          "note-6-range-expr",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-6-range-expr",
          0
         ],
         "destination": [
          "note-6-validation-gate",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-6-validation-order",
          0
         ],
         "destination": [
          "note-6-pack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-6-pack",
          0
         ],
         "destination": [
          "note-6-validation-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-6-validation-gate",
          0
         ],
         "destination": [
          "note-6-channel-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-6-channel-prepend",
          0
         ],
         "destination": [
          "note-6-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-6-type-prepend",
          0
         ],
         "destination": [
          "iac-master-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-address-route",
          1
         ],
         "destination": [
          "score-cc-map-route",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-map-route",
          0
         ],
         "destination": [
          "score-cc-8-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-8-range",
          0
         ],
         "destination": [
          "score-cc-8-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-8-prepend",
          0
         ],
         "destination": [
          "score-cc-8-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-8-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-map-route",
          1
         ],
         "destination": [
          "score-cc-9-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-9-range",
          0
         ],
         "destination": [
          "score-cc-9-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-9-prepend",
          0
         ],
         "destination": [
          "score-cc-9-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-9-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-map-route",
          2
         ],
         "destination": [
          "score-cc-10-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-10-range",
          0
         ],
         "destination": [
          "score-cc-10-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-10-prepend",
          0
         ],
         "destination": [
          "score-cc-10-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-10-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-map-route",
          3
         ],
         "destination": [
          "score-cc-11-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-11-range",
          0
         ],
         "destination": [
          "score-cc-11-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-11-prepend",
          0
         ],
         "destination": [
          "score-cc-11-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-11-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-map-route",
          4
         ],
         "destination": [
          "score-cc-15-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-15-range",
          0
         ],
         "destination": [
          "score-cc-15-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-15-prepend",
          0
         ],
         "destination": [
          "score-cc-15-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-15-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-map-route",
          5
         ],
         "destination": [
          "score-cc-16-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-16-range",
          0
         ],
         "destination": [
          "score-cc-16-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-16-prepend",
          0
         ],
         "destination": [
          "score-cc-16-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-16-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-map-route",
          6
         ],
         "destination": [
          "score-cc-17-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-17-range",
          0
         ],
         "destination": [
          "score-cc-17-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-17-prepend",
          0
         ],
         "destination": [
          "score-cc-17-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-17-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-map-route",
          7
         ],
         "destination": [
          "score-cc-18-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-18-range",
          0
         ],
         "destination": [
          "score-cc-18-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-18-prepend",
          0
         ],
         "destination": [
          "score-cc-18-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-18-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-map-route",
          8
         ],
         "destination": [
          "score-cc-19-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-19-range",
          0
         ],
         "destination": [
          "score-cc-19-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-19-prepend",
          0
         ],
         "destination": [
          "score-cc-19-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-19-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-map-route",
          9
         ],
         "destination": [
          "score-cc-107-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-107-range",
          0
         ],
         "destination": [
          "score-cc-107-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-107-prepend",
          0
         ],
         "destination": [
          "score-cc-107-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-107-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-map-route",
          10
         ],
         "destination": [
          "score-cc-108-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-108-range",
          0
         ],
         "destination": [
          "score-cc-108-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-108-prepend",
          0
         ],
         "destination": [
          "score-cc-108-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-108-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-map-route",
          11
         ],
         "destination": [
          "score-cc-109-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-109-range",
          0
         ],
         "destination": [
          "score-cc-109-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-109-prepend",
          0
         ],
         "destination": [
          "score-cc-109-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-109-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-map-route",
          12
         ],
         "destination": [
          "score-cc-110-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-110-range",
          0
         ],
         "destination": [
          "score-cc-110-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-110-prepend",
          0
         ],
         "destination": [
          "score-cc-110-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-110-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-map-route",
          13
         ],
         "destination": [
          "score-cc-111-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-111-range",
          0
         ],
         "destination": [
          "score-cc-111-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-111-prepend",
          0
         ],
         "destination": [
          "score-cc-111-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-111-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-map-route",
          14
         ],
         "destination": [
          "score-cc-112-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-112-range",
          0
         ],
         "destination": [
          "score-cc-112-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-112-prepend",
          0
         ],
         "destination": [
          "score-cc-112-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-112-type-prepend",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-address-route",
          2
         ],
         "destination": [
          "score-slew-map-route",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-slew-map-route",
          9
         ],
         "destination": [
          "feature-loudness-slew-select",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-slew-select",
          0
         ],
         "destination": [
          "feature-loudness-slew-ms-message-1000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-slew-ms-message-1000",
          0
         ],
         "destination": [
          "feature-loudness-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-slew-select",
          1
         ],
         "destination": [
          "feature-loudness-slew-ms-message-1500",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-slew-ms-message-1500",
          0
         ],
         "destination": [
          "feature-loudness-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-slew-select",
          2
         ],
         "destination": [
          "feature-loudness-slew-ms-message-2000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-slew-ms-message-2000",
          0
         ],
         "destination": [
          "feature-loudness-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-slew-select",
          3
         ],
         "destination": [
          "feature-loudness-slew-ms-message-3000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-slew-ms-message-3000",
          0
         ],
         "destination": [
          "feature-loudness-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-slew-select",
          4
         ],
         "destination": [
          "feature-loudness-slew-ms-message-5000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-loudness-slew-ms-message-5000",
          0
         ],
         "destination": [
          "feature-loudness-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-slew-map-route",
          10
         ],
         "destination": [
          "feature-brightness-slew-select",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-slew-select",
          0
         ],
         "destination": [
          "feature-brightness-slew-ms-message-1000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-slew-ms-message-1000",
          0
         ],
         "destination": [
          "feature-brightness-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-slew-select",
          1
         ],
         "destination": [
          "feature-brightness-slew-ms-message-1500",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-slew-ms-message-1500",
          0
         ],
         "destination": [
          "feature-brightness-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-slew-select",
          2
         ],
         "destination": [
          "feature-brightness-slew-ms-message-2000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-slew-ms-message-2000",
          0
         ],
         "destination": [
          "feature-brightness-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-slew-select",
          3
         ],
         "destination": [
          "feature-brightness-slew-ms-message-3000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-slew-ms-message-3000",
          0
         ],
         "destination": [
          "feature-brightness-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-slew-select",
          4
         ],
         "destination": [
          "feature-brightness-slew-ms-message-5000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-brightness-slew-ms-message-5000",
          0
         ],
         "destination": [
          "feature-brightness-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-slew-map-route",
          11
         ],
         "destination": [
          "feature-density-slew-select",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-slew-select",
          0
         ],
         "destination": [
          "feature-density-slew-ms-message-1000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-slew-ms-message-1000",
          0
         ],
         "destination": [
          "feature-density-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-slew-select",
          1
         ],
         "destination": [
          "feature-density-slew-ms-message-1500",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-slew-ms-message-1500",
          0
         ],
         "destination": [
          "feature-density-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-slew-select",
          2
         ],
         "destination": [
          "feature-density-slew-ms-message-2000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-slew-ms-message-2000",
          0
         ],
         "destination": [
          "feature-density-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-slew-select",
          3
         ],
         "destination": [
          "feature-density-slew-ms-message-3000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-slew-ms-message-3000",
          0
         ],
         "destination": [
          "feature-density-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-slew-select",
          4
         ],
         "destination": [
          "feature-density-slew-ms-message-5000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-density-slew-ms-message-5000",
          0
         ],
         "destination": [
          "feature-density-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-slew-map-route",
          12
         ],
         "destination": [
          "feature-onset-slew-select",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-slew-select",
          0
         ],
         "destination": [
          "feature-onset-slew-ms-message-1000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-slew-ms-message-1000",
          0
         ],
         "destination": [
          "feature-onset-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-slew-select",
          1
         ],
         "destination": [
          "feature-onset-slew-ms-message-1500",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-slew-ms-message-1500",
          0
         ],
         "destination": [
          "feature-onset-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-slew-select",
          2
         ],
         "destination": [
          "feature-onset-slew-ms-message-2000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-slew-ms-message-2000",
          0
         ],
         "destination": [
          "feature-onset-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-slew-select",
          3
         ],
         "destination": [
          "feature-onset-slew-ms-message-3000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-slew-ms-message-3000",
          0
         ],
         "destination": [
          "feature-onset-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-slew-select",
          4
         ],
         "destination": [
          "feature-onset-slew-ms-message-5000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-onset-slew-ms-message-5000",
          0
         ],
         "destination": [
          "feature-onset-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-slew-map-route",
          13
         ],
         "destination": [
          "feature-salience-slew-select",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-slew-select",
          0
         ],
         "destination": [
          "feature-salience-slew-ms-message-1000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-slew-ms-message-1000",
          0
         ],
         "destination": [
          "feature-salience-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-slew-select",
          1
         ],
         "destination": [
          "feature-salience-slew-ms-message-1500",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-slew-ms-message-1500",
          0
         ],
         "destination": [
          "feature-salience-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-slew-select",
          2
         ],
         "destination": [
          "feature-salience-slew-ms-message-2000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-slew-ms-message-2000",
          0
         ],
         "destination": [
          "feature-salience-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-slew-select",
          3
         ],
         "destination": [
          "feature-salience-slew-ms-message-3000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-slew-ms-message-3000",
          0
         ],
         "destination": [
          "feature-salience-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-slew-select",
          4
         ],
         "destination": [
          "feature-salience-slew-ms-message-5000",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "feature-salience-slew-ms-message-5000",
          0
         ],
         "destination": [
          "feature-salience-slew-ms",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-address-route",
          7
         ],
         "destination": [
          "learn-request-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-request-unpack",
          1
         ],
         "destination": [
          "learn-request-pack",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-request-unpack",
          0
         ],
         "destination": [
          "learn-request-pack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-request-pack",
          0
         ],
         "destination": [
          "learn-request-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-request-order",
          1
         ],
         "destination": [
          "learn-request-store-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-request-order",
          0
         ],
         "destination": [
          "learn-request-check-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-request-store-unpack",
          0
         ],
         "destination": [
          "learn-current-cc",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-request-store-unpack",
          1
         ],
         "destination": [
          "learn-current-seconds",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-request-check-unpack",
          0
         ],
         "destination": [
          "learn-request-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-request-check-unpack",
          1
         ],
         "destination": [
          "learn-request-range",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-request-range",
          0
         ],
         "destination": [
          "learn-request-valid",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-request-valid",
          0
         ],
         "destination": [
          "learn-request-start",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-request-start",
          2
         ],
         "destination": [
          "learn-current-cc",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-current-cc",
          0
         ],
         "destination": [
          "learn-sweep-cc-store",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-request-start",
          1
         ],
         "destination": [
          "learn-current-seconds",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-current-seconds",
          0
         ],
         "destination": [
          "learn-duration-ms",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-duration-ms",
          0
         ],
         "destination": [
          "learn-duration-delay",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-request-start",
          0
         ],
         "destination": [
          "learn-run",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-run",
          3
         ],
         "destination": [
          "learn-timers-stop",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-timers-stop",
          0
         ],
         "destination": [
          "learn-sweep-metro",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-timers-stop",
          0
         ],
         "destination": [
          "learn-duration-delay",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-timers-stop",
          0
         ],
         "destination": [
          "learn-sweep-line",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-run",
          2
         ],
         "destination": [
          "learn-normal-cc-close",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-normal-cc-close",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-run",
          1
         ],
         "destination": [
          "learn-sweep-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-sweep-message",
          0
         ],
         "destination": [
          "learn-sweep-line",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-run",
          0
         ],
         "destination": [
          "learn-timers-start",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-timers-start",
          1
         ],
         "destination": [
          "learn-metro-on",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-metro-on",
          0
         ],
         "destination": [
          "learn-sweep-metro",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-sweep-metro",
          0
         ],
         "destination": [
          "learn-sweep-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-timers-start",
          0
         ],
         "destination": [
          "learn-duration-delay",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-sweep-line",
          0
         ],
         "destination": [
          "learn-sweep-rate-limit",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-sweep-rate-limit",
          0
         ],
         "destination": [
          "learn-sweep-value-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-sweep-value-order",
          1
         ],
         "destination": [
          "learn-sweep-pack",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-sweep-value-order",
          0
         ],
         "destination": [
          "learn-sweep-cc-store",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-sweep-cc-store",
          0
         ],
         "destination": [
          "learn-sweep-pack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-sweep-pack",
          0
         ],
         "destination": [
          "learn-sweep-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-sweep-type-prepend",
          0
         ],
         "destination": [
          "iac-master-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-duration-delay",
          0
         ],
         "destination": [
          "learn-finish",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-finish",
          2
         ],
         "destination": [
          "learn-timers-stop",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-finish",
          1
         ],
         "destination": [
          "learn-sweep-zero",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-sweep-zero",
          0
         ],
         "destination": [
          "learn-sweep-line",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-finish",
          0
         ],
         "destination": [
          "learn-normal-cc-open",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-normal-cc-open",
          0
         ],
         "destination": [
          "normal-cc-output-gate",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-address-route",
          8
         ],
         "destination": [
          "learn-note-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-unpack",
          0
         ],
         "destination": [
          "learn-note-channel-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-unpack",
          1
         ],
         "destination": [
          "learn-note-range",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-range",
          0
         ],
         "destination": [
          "learn-note-valid",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-channel-order",
          2
         ],
         "destination": [
          "learn-note-off-channel",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-channel-order",
          1
         ],
         "destination": [
          "learn-note-on-channel",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-channel-order",
          0
         ],
         "destination": [
          "learn-note-range",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-unpack",
          1
         ],
         "destination": [
          "learn-note-on-pack",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-unpack",
          1
         ],
         "destination": [
          "learn-note-off-pack",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-on-velocity",
          0
         ],
         "destination": [
          "learn-note-on-pack",
          2
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-off-velocity",
          0
         ],
         "destination": [
          "learn-note-off-pack",
          2
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-valid",
          0
         ],
         "destination": [
          "learn-note-on-channel",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-on-channel",
          0
         ],
         "destination": [
          "learn-note-on-pack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-on-pack",
          0
         ],
         "destination": [
          "learn-note-on-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-on-order",
          1
         ],
         "destination": [
          "learn-note-delay",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-on-order",
          0
         ],
         "destination": [
          "learn-note-on-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-delay",
          0
         ],
         "destination": [
          "learn-note-off-channel",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-off-channel",
          0
         ],
         "destination": [
          "learn-note-off-pack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-off-pack",
          0
         ],
         "destination": [
          "learn-note-off-type-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-on-type-prepend",
          0
         ],
         "destination": [
          "iac-master-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-off-type-prepend",
          0
         ],
         "destination": [
          "iac-master-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "iac-master-gate",
          0
         ],
         "destination": [
          "score-output-route",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-output-route",
          0
         ],
         "destination": [
          "score-note-output-channel-route",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-note-output-channel-route",
          0
         ],
         "destination": [
          "note-output-1-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-1-unpack",
          1
         ],
         "destination": [
          "note-output-1-flush",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-1-unpack",
          0
         ],
         "destination": [
          "note-output-1-flush",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-1-flush",
          0
         ],
         "destination": [
          "note-output-1-noteout",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-1-flush",
          1
         ],
         "destination": [
          "note-output-1-noteout",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-note-output-channel-route",
          1
         ],
         "destination": [
          "note-output-2-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-2-unpack",
          1
         ],
         "destination": [
          "note-output-2-flush",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-2-unpack",
          0
         ],
         "destination": [
          "note-output-2-flush",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-2-flush",
          0
         ],
         "destination": [
          "note-output-2-noteout",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-2-flush",
          1
         ],
         "destination": [
          "note-output-2-noteout",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-note-output-channel-route",
          2
         ],
         "destination": [
          "note-output-3-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-3-unpack",
          1
         ],
         "destination": [
          "note-output-3-flush",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-3-unpack",
          0
         ],
         "destination": [
          "note-output-3-flush",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-3-flush",
          0
         ],
         "destination": [
          "note-output-3-noteout",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-3-flush",
          1
         ],
         "destination": [
          "note-output-3-noteout",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-note-output-channel-route",
          3
         ],
         "destination": [
          "note-output-4-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-4-unpack",
          1
         ],
         "destination": [
          "note-output-4-flush",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-4-unpack",
          0
         ],
         "destination": [
          "note-output-4-flush",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-4-flush",
          0
         ],
         "destination": [
          "note-output-4-noteout",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-4-flush",
          1
         ],
         "destination": [
          "note-output-4-noteout",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-note-output-channel-route",
          4
         ],
         "destination": [
          "note-output-5-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-5-unpack",
          1
         ],
         "destination": [
          "note-output-5-flush",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-5-unpack",
          0
         ],
         "destination": [
          "note-output-5-flush",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-5-flush",
          0
         ],
         "destination": [
          "note-output-5-noteout",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-5-flush",
          1
         ],
         "destination": [
          "note-output-5-noteout",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-note-output-channel-route",
          5
         ],
         "destination": [
          "note-output-6-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-6-unpack",
          1
         ],
         "destination": [
          "note-output-6-flush",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-6-unpack",
          0
         ],
         "destination": [
          "note-output-6-flush",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-6-flush",
          0
         ],
         "destination": [
          "note-output-6-noteout",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "note-output-6-flush",
          1
         ],
         "destination": [
          "note-output-6-noteout",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-output-route",
          1
         ],
         "destination": [
          "score-cc-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-unpack",
          1
         ],
         "destination": [
          "score-cc-value-store",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-unpack",
          0
         ],
         "destination": [
          "score-cc-controller-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-controller-order",
          1
         ],
         "destination": [
          "score-cc-ctlout",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-controller-order",
          0
         ],
         "destination": [
          "score-cc-value-store",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-value-store",
          0
         ],
         "destination": [
          "score-cc-ctlout",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-cc-channel-load",
          0
         ],
         "destination": [
          "score-cc-ctlout",
          2
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-address-route",
          3
         ],
         "destination": [
          "heartbeat-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "heartbeat-order",
          1
         ],
         "destination": [
          "heartbeat-stop",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "heartbeat-stop",
          0
         ],
         "destination": [
          "heartbeat-delay",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "heartbeat-order",
          0
         ],
         "destination": [
          "heartbeat-delay",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "heartbeat-delay",
          0
         ],
         "destination": [
          "release-all",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-address-route",
          4
         ],
         "destination": [
          "release-all",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "release-all",
          0
         ],
         "destination": [
          "note-output-1-flush",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "release-all",
          1
         ],
         "destination": [
          "note-output-2-flush",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "release-all",
          2
         ],
         "destination": [
          "note-output-3-flush",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "release-all",
          3
         ],
         "destination": [
          "note-output-4-flush",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "release-all",
          4
         ],
         "destination": [
          "note-output-5-flush",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "release-all",
          5
         ],
         "destination": [
          "note-output-6-flush",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "release-all",
          6
         ],
         "destination": [
          "alloff-1-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "release-all",
          7
         ],
         "destination": [
          "alloff-2-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "release-all",
          8
         ],
         "destination": [
          "alloff-3-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "release-all",
          9
         ],
         "destination": [
          "alloff-4-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "release-all",
          10
         ],
         "destination": [
          "alloff-5-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "release-all",
          11
         ],
         "destination": [
          "alloff-6-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "release-all",
          12
         ],
         "destination": [
          "learn-finish",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "release-all",
          13
         ],
         "destination": [
          "learn-note-stop",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "learn-note-stop",
          0
         ],
         "destination": [
          "learn-note-delay",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "alloff-1-message",
          0
         ],
         "destination": [
          "alloff-1-ctlout",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "alloff-2-message",
          0
         ],
         "destination": [
          "alloff-2-ctlout",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "alloff-3-message",
          0
         ],
         "destination": [
          "alloff-3-ctlout",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "alloff-4-message",
          0
         ],
         "destination": [
          "alloff-4-ctlout",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "alloff-5-message",
          0
         ],
         "destination": [
          "alloff-5-ctlout",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "alloff-6-message",
          0
         ],
         "destination": [
          "alloff-6-ctlout",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-address-route",
          5
         ],
         "destination": [
          "capture-duration-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-duration-prepend",
          0
         ],
         "destination": [
          "capture-task-7-stub-outlet",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-address-route",
          6
         ],
         "destination": [
          "meso-status-outlet",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-address-route",
          9
         ],
         "destination": [
          "sampler-subpatch",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-address-route",
          10
         ],
         "destination": [
          "sampler-subpatch",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-7",
          0
         ],
         "destination": [
          "sampler-subpatch",
          2
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "release-all",
          0
         ],
         "destination": [
          "sampler-subpatch",
          3
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "score-address-route",
          6
         ],
         "destination": [
          "sampler-subpatch",
          4
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "sampler-subpatch",
          0
         ],
         "destination": [
          "sampler-left-outlet",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "sampler-subpatch",
          1
         ],
         "destination": [
          "sampler-right-outlet",
          0
         ]
        }
       }
      ]
     }
    }
   },
   {
    "box": {
     "id": "capture-subpatch",
     "maxclass": "newobj",
     "patching_rect": [
      1660,
      155,
      110,
      22
     ],
     "numinlets": 4,
     "numoutlets": 0,
     "text": "p euterpe-capture",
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
      "rect": [
       50,
       50,
       1840,
       1840
      ],
      "boxes": [
       {
        "box": {
         "id": "capture-task-7-stub-note",
         "maxclass": "comment",
         "patching_rect": [
          20,
          1550,
          1790,
          35
         ],
         "numinlets": 1,
         "numoutlets": 0,
         "text": "Lottery In capture: 12 s rolling stereo pre-roll; /eu/capture exports at most 9 s as local 24-bit WAV (≤4 MiB) at the running DSP sample rate. Max never changes Live transport/playhead. Owner approved local writing. Requires Max 9 for v8.",
         "linecount": 2
        }
       },
       {
        "box": {
         "id": "capture-preroll-buffer",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          1595,
          285,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "float",
          "bang"
         ],
         "text": "buffer~ euterpe_capture_preroll 12000 2"
        }
       },
       {
        "box": {
         "id": "capture-preroll-record",
         "maxclass": "newobj",
         "patching_rect": [
          330,
          1595,
          270,
          22
         ],
         "numinlets": 4,
         "numoutlets": 1,
         "outlettype": [
          "signal"
         ],
         "text": "record~ euterpe_capture_preroll 2 @loop 1 @append 1"
        }
       },
       {
        "box": {
         "id": "capture-record-on-load",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          1630,
          80,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "loadmess 1"
        }
       },
       {
        "box": {
         "id": "capture-phase-snapshot",
         "maxclass": "newobj",
         "patching_rect": [
          610,
          1595,
          70,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "float"
         ],
         "text": "snapshot~ 100"
        }
       },
       {
        "box": {
         "id": "capture-export-buffer",
         "maxclass": "newobj",
         "patching_rect": [
          700,
          1595,
          430,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "float",
          "bang"
         ],
         "text": "buffer~ euterpe_capture_export 9000 2 @filetype wave @format int24"
        }
       },
       {
        "box": {
         "id": "capture-sample-rate-order",
         "maxclass": "newobj",
         "patching_rect": [
          270,
          1710,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "float",
          "float"
         ],
         "text": "t f f"
        }
       },
       {
        "box": {
         "id": "capture-sample-rate-valid",
         "maxclass": "newobj",
         "patching_rect": [
          330,
          1710,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          "int"
         ],
         "text": "> 0"
        }
       },
       {
        "box": {
         "id": "capture-sample-rate-gate",
         "maxclass": "newobj",
         "patching_rect": [
          380,
          1710,
          55,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "gate 1"
        }
       },
       {
        "box": {
         "id": "capture-sample-rate-dispatch",
         "maxclass": "newobj",
         "patching_rect": [
          450,
          1710,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "float",
          "float"
         ],
         "text": "t f f"
        }
       },
       {
        "box": {
         "id": "capture-buffer-sr-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          510,
          1710,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend sr"
        }
       },
       {
        "box": {
         "id": "capture-buffer-config-order",
         "maxclass": "newobj",
         "patching_rect": [
          610,
          1740,
          50,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "bang",
          "float"
         ],
         "text": "t b f"
        }
       },
       {
        "box": {
         "id": "capture-preroll-resize-message",
         "maxclass": "message",
         "patching_rect": [
          680,
          1740,
          115,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "setsize 12000 2"
        }
       },
       {
        "box": {
         "id": "capture-export-resize-message",
         "maxclass": "message",
         "patching_rect": [
          810,
          1740,
          110,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "setsize 9000 2"
        }
       },
       {
        "box": {
         "id": "capture-script-samplerate-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          610,
          1710,
          145,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend samplerate"
        }
       },
       {
        "box": {
         "id": "capture-script",
         "maxclass": "newobj",
         "patching_rect": [
          1150,
          1595,
          180,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "v8 euterpe_capture.js",
         "varname": "euterpe_capture_script"
        }
       },
       {
        "box": {
         "id": "capture-script-route",
         "maxclass": "newobj",
         "patching_rect": [
          1350,
          1595,
          155,
          22
         ],
         "numinlets": 5,
         "numoutlets": 5,
         "outlettype": [
          "",
          "",
          "",
          "",
          ""
         ],
         "text": "route capture resume ack busy"
        }
       },
       {
        "box": {
         "id": "capture-control-defer",
         "maxclass": "newobj",
         "patching_rect": [
          1350,
          1630,
          75,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "deferlow"
        }
       },
       {
        "box": {
         "id": "capture-control-order",
         "maxclass": "newobj",
         "patching_rect": [
          1440,
          1630,
          55,
          22
         ],
         "numinlets": 1,
         "numoutlets": 3,
         "outlettype": [
          "bang",
          "bang",
          "bang"
         ],
         "text": "t b b b"
        }
       },
       {
        "box": {
         "id": "capture-stop-record-message",
         "maxclass": "message",
         "patching_rect": [
          1520,
          1630,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "0"
        }
       },
       {
        "box": {
         "id": "capture-start-record-message",
         "maxclass": "message",
         "patching_rect": [
          1570,
          1630,
          35,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "1"
        }
       },
       {
        "box": {
         "id": "capture-begin-message",
         "maxclass": "message",
         "patching_rect": [
          1620,
          1630,
          55,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "begin"
        }
       },
       {
        "box": {
         "id": "capture-busy-message",
         "maxclass": "message",
         "patching_rect": [
          1690,
          1630,
          45,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "busy"
        }
       },
       {
        "box": {
         "id": "capture-ack-success-unpack",
         "maxclass": "newobj",
         "patching_rect": [
          1370,
          1515,
          80,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "symbol",
          "float"
         ],
         "text": "unpack s f"
        }
       },
       {
        "box": {
         "id": "capture-ack-success-pack",
         "maxclass": "newobj",
         "patching_rect": [
          1460,
          1515,
          75,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "pack s f"
        }
       },
       {
        "box": {
         "id": "capture-phase-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          610,
          1630,
          110,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend phase"
        }
       },
       {
        "box": {
         "id": "capture-recording-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          20,
          1710,
          130,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend recording"
        }
       },
       {
        "box": {
         "id": "capture-written-message",
         "maxclass": "message",
         "patching_rect": [
          800,
          1630,
          60,
          22
         ],
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "written"
        }
       },
       {
        "box": {
         "id": "capture-patch-path-request",
         "maxclass": "newobj",
         "patching_rect": [
          900,
          1630,
          95,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "loadmess path"
        }
       },
       {
        "box": {
         "id": "capture-thispatcher",
         "maxclass": "newobj",
         "patching_rect": [
          1010,
          1630,
          90,
          22
         ],
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "",
          "symbol"
         ],
         "text": "thispatcher"
        }
       },
       {
        "box": {
         "id": "capture-path-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          900,
          1670,
          120,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend patchdir"
        }
       },
       {
        "box": {
         "id": "capture-ack-address-prepend",
         "maxclass": "newobj",
         "patching_rect": [
          1520,
          1555,
          180,
          22
         ],
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "text": "prepend /eu/captured"
        }
       },
       {
        "box": {
         "id": "capture-ack-sender",
         "maxclass": "newobj",
         "patching_rect": [
          1520,
          1595,
          205,
          22
         ],
         "numinlets": 1,
         "numoutlets": 0,
         "text": "udpsend 127.0.0.1 9004",
         "varname": "capture_ack_sender_9004"
        }
       },
       {
        "box": {
         "id": "capture-lottery-left",
         "maxclass": "inlet",
         "patching_rect": [
          20,
          1750,
          55,
          22
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          "signal"
         ],
         "index": 1,
         "comment": ""
        }
       },
       {
        "box": {
         "id": "capture-lottery-right",
         "maxclass": "inlet",
         "patching_rect": [
          90,
          1750,
          55,
          22
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          "signal"
         ],
         "index": 2,
         "comment": ""
        }
       },
       {
        "box": {
         "id": "capture-control-input",
         "maxclass": "inlet",
         "patching_rect": [
          170,
          1750,
          45,
          22
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "index": 3,
         "comment": ""
        }
       },
       {
        "box": {
         "id": "capture-sample-rate",
         "maxclass": "inlet",
         "patching_rect": [
          240,
          1750,
          55,
          22
         ],
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "index": 4,
         "comment": ""
        }
       }
      ],
      "lines": [
       {
        "patchline": {
         "source": [
          "capture-script",
          0
         ],
         "destination": [
          "capture-script-route",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-script-route",
          0
         ],
         "destination": [
          "capture-control-defer",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-control-defer",
          0
         ],
         "destination": [
          "capture-control-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-control-order",
          2
         ],
         "destination": [
          "capture-phase-snapshot",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-phase-snapshot",
          0
         ],
         "destination": [
          "capture-phase-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-phase-prepend",
          0
         ],
         "destination": [
          "capture-script",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-control-order",
          1
         ],
         "destination": [
          "capture-stop-record-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-stop-record-message",
          0
         ],
         "destination": [
          "capture-preroll-record",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-stop-record-message",
          0
         ],
         "destination": [
          "capture-recording-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-recording-prepend",
          0
         ],
         "destination": [
          "capture-script",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-control-order",
          0
         ],
         "destination": [
          "capture-begin-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-begin-message",
          0
         ],
         "destination": [
          "capture-script",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-script-route",
          1
         ],
         "destination": [
          "capture-start-record-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-start-record-message",
          0
         ],
         "destination": [
          "capture-preroll-record",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-start-record-message",
          0
         ],
         "destination": [
          "capture-recording-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-script-route",
          2
         ],
         "destination": [
          "capture-ack-success-unpack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-ack-success-unpack",
          0
         ],
         "destination": [
          "capture-ack-success-pack",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-ack-success-unpack",
          1
         ],
         "destination": [
          "capture-ack-success-pack",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-ack-success-pack",
          0
         ],
         "destination": [
          "capture-ack-address-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-script-route",
          3
         ],
         "destination": [
          "capture-busy-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-busy-message",
          0
         ],
         "destination": [
          "capture-ack-address-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-ack-address-prepend",
          0
         ],
         "destination": [
          "capture-ack-sender",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-sample-rate-order",
          1
         ],
         "destination": [
          "capture-sample-rate-valid",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-sample-rate-valid",
          0
         ],
         "destination": [
          "capture-sample-rate-gate",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-sample-rate-order",
          0
         ],
         "destination": [
          "capture-sample-rate-gate",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-sample-rate-gate",
          0
         ],
         "destination": [
          "capture-sample-rate-dispatch",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-sample-rate-dispatch",
          1
         ],
         "destination": [
          "capture-buffer-config-order",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-buffer-config-order",
          1
         ],
         "destination": [
          "capture-buffer-sr-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-buffer-config-order",
          0
         ],
         "destination": [
          "capture-preroll-resize-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-buffer-config-order",
          0
         ],
         "destination": [
          "capture-export-resize-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-buffer-sr-prepend",
          0
         ],
         "destination": [
          "capture-preroll-buffer",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-buffer-sr-prepend",
          0
         ],
         "destination": [
          "capture-export-buffer",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-preroll-resize-message",
          0
         ],
         "destination": [
          "capture-preroll-buffer",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-export-resize-message",
          0
         ],
         "destination": [
          "capture-export-buffer",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-sample-rate-dispatch",
          0
         ],
         "destination": [
          "capture-script-samplerate-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-script-samplerate-prepend",
          0
         ],
         "destination": [
          "capture-script",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-export-buffer",
          1
         ],
         "destination": [
          "capture-written-message",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-written-message",
          0
         ],
         "destination": [
          "capture-script",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-record-on-load",
          0
         ],
         "destination": [
          "capture-preroll-record",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-record-on-load",
          0
         ],
         "destination": [
          "capture-recording-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-patch-path-request",
          0
         ],
         "destination": [
          "capture-thispatcher",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-thispatcher",
          1
         ],
         "destination": [
          "capture-path-prepend",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-path-prepend",
          0
         ],
         "destination": [
          "capture-script",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-preroll-record",
          0
         ],
         "destination": [
          "capture-phase-snapshot",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-lottery-left",
          0
         ],
         "destination": [
          "capture-preroll-record",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-lottery-right",
          0
         ],
         "destination": [
          "capture-preroll-record",
          1
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-control-input",
          0
         ],
         "destination": [
          "capture-script",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "capture-sample-rate",
          0
         ],
         "destination": [
          "capture-sample-rate-order",
          0
         ]
        }
       }
      ]
     }
    }
   },
   {
    "box": {
     "id": "meso-status-outlet",
     "maxclass": "outlet",
     "patching_rect": [
      1790,
      183,
      35,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "comment": "Meso /eu/status OSC summary for later Mira displays",
     "index": 1
    }
   },
   {
    "box": {
     "id": "sampler-blackhole-dac",
     "maxclass": "newobj",
     "patching_rect": [
      1760,
      230,
      90,
      22
     ],
     "numinlets": 2,
     "numoutlets": 0,
     "text": "dac~ 15 16",
     "varname": "sampler_blackhole_5_6_output"
    }
   },
   {
    "box": {
     "id": "sampler-blackhole-route-note",
     "maxclass": "comment",
     "patching_rect": [
      1420,
      215,
      950,
      35
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Max sampler only → BlackHole 5–6 (aggregate outputs 15/16); master, /eu/alloff and heartbeat-loss gated. Live must not output to these channels.",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "iac-parent-label",
     "maxclass": "comment",
     "patching_rect": [
      1420,
      180,
      370,
      38
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Map v1; IAC MIDI output is closed until owner opens it.",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "lottery-heading",
     "maxclass": "comment",
     "patching_rect": [
      20,
      215,
      520,
      24
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "LOTTERY IN MIC (source 0)"
    }
   },
   {
    "box": {
     "id": "lottery-adc",
     "maxclass": "newobj",
     "patching_rect": [
      20,
      250,
      100,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "signal",
      "signal"
     ],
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
     "outlettype": [
      "float"
     ],
     "patching_rect": [
      135.0,
      250.0,
      65.0,
      22.0
     ],
     "presentation": 1,
     "presentation_rect": [
      535.0,
      143.0,
      47.0,
      74.0
     ]
    }
   },
   {
    "box": {
     "id": "lottery-channel-2-meter",
     "maxclass": "meter~",
     "numinlets": 1,
     "numoutlets": 1,
     "orientation": 2,
     "outlettype": [
      "float"
     ],
     "patching_rect": [
      210.0,
      250.0,
      65.0,
      22.0
     ],
     "presentation": 1,
     "presentation_rect": [
      588.0,
      143.0,
      45.0,
      73.5
     ]
    }
   },
   {
    "box": {
     "id": "lottery-sum",
     "maxclass": "newobj",
     "patching_rect": [
      20,
      282,
      40,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "+~"
    }
   },
   {
    "box": {
     "id": "lottery-half",
     "maxclass": "newobj",
     "patching_rect": [
      20,
      312,
      55,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "*~ 0.5"
    }
   },
   {
    "box": {
     "id": "lottery-selector",
     "maxclass": "newobj",
     "patching_rect": [
      20,
      350,
      95,
      22
     ],
     "numinlets": 4,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "selector~ 3 3",
     "varname": "lottery_channel_select"
    }
   },
   {
    "box": {
     "id": "lottery-selected-meter",
     "maxclass": "meter~",
     "patching_rect": [
      135,
      350,
      65,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ]
    }
   },
   {
    "box": {
     "id": "lottery-select-1",
     "maxclass": "message",
     "patching_rect": [
      20,
      385,
      35,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "1"
    }
   },
   {
    "box": {
     "id": "lottery-select-1-label",
     "maxclass": "comment",
     "patching_rect": [
      60,
      385,
      150,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Select channel 1"
    }
   },
   {
    "box": {
     "id": "lottery-select-2",
     "maxclass": "message",
     "patching_rect": [
      175,
      385,
      35,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "2"
    }
   },
   {
    "box": {
     "id": "lottery-select-2-label",
     "maxclass": "comment",
     "patching_rect": [
      215,
      385,
      150,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Select channel 2"
    }
   },
   {
    "box": {
     "id": "lottery-select-3",
     "maxclass": "message",
     "patching_rect": [
      330,
      385,
      35,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "3"
    }
   },
   {
    "box": {
     "id": "lottery-select-3-label",
     "maxclass": "comment",
     "patching_rect": [
      370,
      385,
      150,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Select sum / 2 (default)"
    }
   },
   {
    "box": {
     "id": "lottery-meter-labels",
     "maxclass": "comment",
     "patching_rect": [
      285,
      250,
      300,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Ch 1 / Ch 2 / selected signal meters (display only)"
    }
   },
   {
    "box": {
     "id": "lottery-selector-note",
     "maxclass": "comment",
     "patching_rect": [
      285,
      282,
      360,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "selector~ 3 3 opens input 3 at load: phase-safe mono average (ch 1 + ch 2) / 2."
    }
   },
   {
    "box": {
     "id": "lottery-dc-lowpass",
     "maxclass": "newobj",
     "patching_rect": [
      160,
      430,
      115,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "onepole~ 0.0026179909"
    }
   },
   {
    "box": {
     "id": "lottery-dc-highpass",
     "maxclass": "newobj",
     "patching_rect": [
      285,
      430,
      40,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "-~"
    }
   },
   {
    "box": {
     "id": "lottery-dc-block-note",
     "maxclass": "comment",
     "patching_rect": [
      410,
      430,
      560,
      38
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Analysis only: selected mic minus onepole~ 20 Hz low-pass; a0 = sin(20π/24000) at 48 kHz. Blocks DC and attenuates subsonic content before pitch, brightness and RMS.",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "lottery-pitch-selector",
     "maxclass": "newobj",
     "patching_rect": [
      20,
      430,
      95,
      22
     ],
     "numinlets": 3,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "selector~ 2",
     "varname": "lottery_pitch_source_select"
    }
   },
   {
    "box": {
     "id": "lottery-sigmund",
     "maxclass": "newobj",
     "patching_rect": [
      150,
      430,
      130,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "float",
      "float"
     ],
     "text": "sigmund~ @npts 4096 @hop 1024 pitch env",
     "varname": "lottery_sigmund"
    }
   },
   {
    "box": {
     "id": "lottery-zerox",
     "maxclass": "newobj",
     "patching_rect": [
      345,
      430,
      60,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "signal",
      "signal"
     ],
     "text": "zerox~"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-normalize",
     "maxclass": "newobj",
     "patching_rect": [
      20,
      470,
      285,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr ($f1 < 0.) * -1. + ($f1 >= 0.) * min(127.\\, max(0.\\, $f1))"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-store",
     "maxclass": "newobj",
     "patching_rect": [
      20,
      500,
      45,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "f -1."
    }
   },
   {
    "box": {
     "id": "lottery-env-offset-add",
     "maxclass": "newobj",
     "patching_rect": [
      175,
      470,
      65,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "+ 0."
    }
   },
   {
    "box": {
     "id": "lottery-env-offset-load",
     "maxclass": "newobj",
     "patching_rect": [
      175,
      500,
      100,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "loadmess 0."
    }
   },
   {
    "box": {
     "id": "lottery-env-offset-number",
     "maxclass": "flonum",
     "patching_rect": [
      285,
      500,
      60,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      "bang"
     ],
     "format": 6,
     "parameter_enable": 1,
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
     "patching_rect": [
      350,
      500,
      190,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Editable RMS dBFS correction"
    }
   },
   {
    "box": {
     "id": "lottery-loudness-clip",
     "maxclass": "newobj",
     "patching_rect": [
      175,
      530,
      95,
      22
     ],
     "numinlets": 3,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "clip -120. 6."
    }
   },
   {
    "box": {
     "id": "lottery-loudness-store",
     "maxclass": "newobj",
     "patching_rect": [
      175,
      560,
      55,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "f -120."
    }
   },
   {
    "box": {
     "id": "lottery-rms-average",
     "maxclass": "newobj",
     "patching_rect": [
      780,
      870,
      150,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "average~ 192000 @mode rms"
    }
   },
   {
    "box": {
     "id": "lottery-rms-snapshot",
     "maxclass": "newobj",
     "patching_rect": [
      780,
      900,
      75,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "snapshot~"
    }
   },
   {
    "box": {
     "id": "lottery-rms-dbfs",
     "maxclass": "newobj",
     "patching_rect": [
      780,
      930,
      280,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr 20. * log10(max($f1\\, 0.000001))"
    }
   },
   {
    "box": {
     "id": "lottery-rms-loudness-note",
     "maxclass": "comment",
     "patching_rect": [
      780,
      960,
      520,
      38
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Lottery In loudness and onset reference: 125 ms RMS amplitude → 20·log10(max(RMS, 1e-6)) dBFS, clipped to -120..6.",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "lottery-env-dbfs-store",
     "maxclass": "newobj",
     "patching_rect": [
      285,
      560,
      55,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "f -120."
    }
   },
   {
    "box": {
     "id": "lottery-env-dbfs-display",
     "maxclass": "flonum",
     "patching_rect": [
      285,
      590,
      60,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      "bang"
     ],
     "format": 6,
     "parameter_enable": 1,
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
     "patching_rect": [
      350,
      620,
      105,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "loadmess -120."
    }
   },
   {
    "box": {
     "id": "lottery-env-dbfs-display-label",
     "maxclass": "comment",
     "patching_rect": [
      350,
      590,
      190,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "dBFS (display only)"
    }
   },
   {
    "box": {
     "id": "lottery-onset-frame-order",
     "maxclass": "newobj",
     "patching_rect": [
      175,
      605,
      55,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "float",
      "bang"
     ],
     "text": "t f b"
    }
   },
   {
    "box": {
     "id": "lottery-onset-floor",
     "maxclass": "newobj",
     "patching_rect": [
      175,
      635,
      45,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "f -120."
    }
   },
   {
    "box": {
     "id": "lottery-onset-threshold-number",
     "maxclass": "flonum",
     "patching_rect": [
      280,
      605,
      60,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      "bang"
     ],
     "format": 6,
     "parameter_enable": 1,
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
     "patching_rect": [
      280,
      635,
      90,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "loadmess 6."
    }
   },
   {
    "box": {
     "id": "lottery-onset-threshold-label",
     "maxclass": "comment",
     "patching_rect": [
      345,
      605,
      210,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Editable rise dB (default 6)"
    }
   },
   {
    "box": {
     "id": "lottery-onset-env-order",
     "maxclass": "newobj",
     "patching_rect": [
      175,
      665,
      50,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "float",
      "float"
     ],
     "text": "t f f"
    }
   },
   {
    "box": {
     "id": "lottery-onset-current",
     "maxclass": "newobj",
     "patching_rect": [
      175,
      695,
      55,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "f -120."
    }
   },
   {
    "box": {
     "id": "lottery-onset-detect-order",
     "maxclass": "newobj",
     "patching_rect": [
      245,
      665,
      50,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "float",
      "bang"
     ],
     "text": "t f b"
    }
   },
   {
    "box": {
     "id": "lottery-onset-detect-inputs",
     "maxclass": "newobj",
     "patching_rect": [
      245,
      695,
      100,
      22
     ],
     "numinlets": 3,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "pack f f f"
    }
   },
   {
    "box": {
     "id": "lottery-onset-rise-test",
     "maxclass": "newobj",
     "patching_rect": [
      245,
      725,
      180,
      22
     ],
     "numinlets": 3,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr ($f1 - $f2) > $f3"
    }
   },
   {
    "box": {
     "id": "lottery-onset-floor-inputs",
     "maxclass": "newobj",
     "patching_rect": [
      465,
      665,
      75,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "pack f f"
    }
   },
   {
    "box": {
     "id": "lottery-onset-floor-next",
     "maxclass": "newobj",
     "patching_rect": [
      465,
      695,
      180,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr min($f1\\, $f2 + 1.)"
    }
   },
   {
    "box": {
     "id": "lottery-onset-floor-label",
     "maxclass": "comment",
     "patching_rect": [
      665,
      695,
      430,
      38
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Floor follows falls immediately and rises 1 dB per 125 ms frame; onset resets it to the current envelope.",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "lottery-onset-select",
     "maxclass": "newobj",
     "patching_rect": [
      245,
      755,
      50,
      22
     ],
     "numinlets": 2,
     "numoutlets": 2,
     "outlettype": [
      "bang",
      ""
     ],
     "text": "sel 1"
    }
   },
   {
    "box": {
     "id": "lottery-onset-one",
     "maxclass": "message",
     "patching_rect": [
      245,
      785,
      35,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "1"
    }
   },
   {
    "box": {
     "id": "lottery-onset-hold",
     "maxclass": "newobj",
     "patching_rect": [
      245,
      815,
      80,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "speedlim 80"
    }
   },
   {
    "box": {
     "id": "lottery-onset-latch",
     "maxclass": "newobj",
     "patching_rect": [
      245,
      845,
      45,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "int"
     ],
     "text": "i 0",
     "varname": "lottery_onset_latch"
    }
   },
   {
    "box": {
     "id": "lottery-crossings-average",
     "maxclass": "newobj",
     "patching_rect": [
      345,
      470,
      120,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "average~ 192000",
     "varname": "lottery_crossings_frame_average"
    }
   },
   {
    "box": {
     "id": "lottery-snapshot",
     "maxclass": "newobj",
     "patching_rect": [
      345,
      500,
      75,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "snapshot~"
    }
   },
   {
    "box": {
     "id": "lottery-brightness-inputs",
     "maxclass": "newobj",
     "patching_rect": [
      345,
      530,
      75,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "pak f f"
    }
   },
   {
    "box": {
     "id": "lottery-brightness-rate",
     "maxclass": "newobj",
     "patching_rect": [
      345,
      560,
      180,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr $f1 * $f2 / 2."
    }
   },
   {
    "box": {
     "id": "lottery-brightness-clip",
     "maxclass": "newobj",
     "patching_rect": [
      345,
      590,
      100,
      22
     ],
     "numinlets": 3,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "clip 0. 24000."
    }
   },
   {
    "box": {
     "id": "lottery-brightness-window-samples",
     "maxclass": "newobj",
     "patching_rect": [
      780,
      470,
      150,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr int($f1 * 0.125)"
    }
   },
   {
    "box": {
     "id": "lottery-brightness-accumulation-label",
     "maxclass": "comment",
     "patching_rect": [
      780,
      530,
      520,
      38
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "zerox~ right outlet emits positive unit impulses; average~'s default bipolar mode averages crossings over 0.125 × sample-rate samples. Frequency = mean/sample × sample rate / 2.",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "lottery-metro",
     "maxclass": "newobj",
     "patching_rect": [
      520,
      950,
      80,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "bang"
     ],
     "text": "metro 125",
     "varname": "lottery_metro"
    }
   },
   {
    "box": {
     "id": "lottery-sample-order",
     "maxclass": "newobj",
     "patching_rect": [
      520,
      980,
      100,
      22
     ],
     "numinlets": 1,
     "numoutlets": 5,
     "outlettype": [
      "bang",
      "bang",
      "bang",
      "bang",
      "bang"
     ],
     "text": "t b b b b b"
    }
   },
   {
    "box": {
     "id": "lottery-rms-sample-order",
     "maxclass": "newobj",
     "patching_rect": [
      630,
      980,
      50,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "bang",
      "bang"
     ],
     "text": "t b b"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-env-order",
     "maxclass": "newobj",
     "patching_rect": [
      520,
      1010,
      50,
      22
     ],
     "numinlets": 1,
     "numoutlets": 3,
     "outlettype": [
      "bang",
      "bang",
      "bang"
     ],
     "text": "t b b b"
    }
   },
   {
    "box": {
     "id": "lottery-counter",
     "maxclass": "newobj",
     "patching_rect": [
      520,
      1040,
      150,
      22
     ],
     "numinlets": 5,
     "numoutlets": 4,
     "outlettype": [
      "int",
      "",
      "",
      "int"
     ],
     "text": "counter 1 2147483647",
     "varname": "lottery_sequence"
    }
   },
   {
    "box": {
     "id": "lottery-source-constant",
     "maxclass": "newobj",
     "patching_rect": [
      680,
      1040,
      95,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "loadmess 0"
    }
   },
   {
    "box": {
     "id": "lottery-feature-pack",
     "maxclass": "newobj",
     "patching_rect": [
      520,
      1070,
      165,
      22
     ],
     "numinlets": 7,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "pack i i f f i f f",
     "varname": "lottery_feature_pack"
    }
   },
   {
    "box": {
     "id": "lottery-send-order",
     "maxclass": "newobj",
     "patching_rect": [
      520,
      1100,
      45,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "bang",
      ""
     ],
     "text": "t b l"
    }
   },
   {
    "box": {
     "id": "lottery-prepend",
     "maxclass": "newobj",
     "patching_rect": [
      520,
      1130,
      190,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "prepend /euterpe/features",
     "varname": "lottery_osc_prepend"
    }
   },
   {
    "box": {
     "id": "lottery-monitor-gate",
     "maxclass": "newobj",
     "patching_rect": [
      520,
      1160,
      55,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "gate 1"
    }
   },
   {
    "box": {
     "id": "lottery-monitor-close-on-load",
     "maxclass": "newobj",
     "patching_rect": [
      740,
      1160,
      85,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "loadmess 0"
    }
   },
   {
    "box": {
     "id": "lottery-onset-reset",
     "maxclass": "message",
     "patching_rect": [
      740,
      1100,
      35,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "0"
    }
   },
   {
    "box": {
     "id": "lottery-onset-read-reset-order",
     "maxclass": "newobj",
     "patching_rect": [
      790,
      1100,
      50,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "bang",
      "bang"
     ],
     "text": "t b b"
    }
   },
   {
    "box": {
     "id": "lottery-salience-pair",
     "maxclass": "newobj",
     "patching_rect": [
      175,
      875,
      110,
      22
     ],
     "numinlets": 4,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "pack f f f f"
    }
   },
   {
    "box": {
     "id": "lottery-salience-gate-number",
     "maxclass": "flonum",
     "patching_rect": [
      500,
      875,
      60,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      "bang"
     ],
     "format": 6,
     "parameter_enable": 1,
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
     "patching_rect": [
      500,
      905,
      100,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "loadmess -60."
    }
   },
   {
    "box": {
     "id": "lottery-salience-gate-label",
     "maxclass": "comment",
     "patching_rect": [
      565,
      875,
      300,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Editable salience floor (default -60 dBFS)"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-stability-order",
     "maxclass": "newobj",
     "patching_rect": [
      175,
      805,
      90,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "float",
      "float"
     ],
     "text": "t f f"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-change",
     "maxclass": "newobj",
     "patching_rect": [
      175,
      905,
      45,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "int"
     ],
     "text": "-"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-change-initial",
     "maxclass": "newobj",
     "patching_rect": [
      230,
      905,
      95,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "loadmess -1."
    }
   },
   {
    "box": {
     "id": "lottery-salience",
     "maxclass": "newobj",
     "patching_rect": [
      175,
      935,
      430,
      22
     ],
     "numinlets": 4,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr ($f1 >= 0. && $f2 >= $f3) * max(0.\\, 1. - (abs($f4) / 0.5))"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-reset",
     "maxclass": "message",
     "patching_rect": [
      685,
      1010,
      45,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "-1."
    }
   },
   {
    "box": {
     "id": "lottery-density-counter",
     "maxclass": "newobj",
     "patching_rect": [
      620,
      1250,
      110,
      22
     ],
     "numinlets": 5,
     "numoutlets": 4,
     "outlettype": [
      "int",
      "",
      "",
      "int"
     ],
     "text": "counter 0 20"
    }
   },
   {
    "box": {
     "id": "lottery-density-value",
     "maxclass": "newobj",
     "patching_rect": [
      750,
      1250,
      45,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "int"
     ],
     "text": "i 0",
     "varname": "lottery_onsets_per_second"
    }
   },
   {
    "box": {
     "id": "lottery-density-clock",
     "maxclass": "newobj",
     "patching_rect": [
      620,
      1290,
      80,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "bang"
     ],
     "text": "metro 1000"
    }
   },
   {
    "box": {
     "id": "lottery-density-clock-start",
     "maxclass": "newobj",
     "patching_rect": [
      710,
      1290,
      85,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "loadmess 1"
    }
   },
   {
    "box": {
     "id": "lottery-density-clock-order",
     "maxclass": "newobj",
     "patching_rect": [
      620,
      1325,
      50,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "bang",
      "bang"
     ],
     "text": "t b b"
    }
   },
   {
    "box": {
     "id": "lottery-density-reset",
     "maxclass": "message",
     "patching_rect": [
      710,
      1325,
      35,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "0"
    }
   },
   {
    "box": {
     "id": "lottery-density-note",
     "maxclass": "comment",
     "patching_rect": [
      800,
      1250,
      500,
      38
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Density is the local Lottery In accepted onset count in a one-second bucket (0–20 onsets/s).",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "voice-heading",
     "maxclass": "comment",
     "patching_rect": [
      820,
      215,
      520,
      24
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "OUTPUT TAP (analysis only; source 1)"
    }
   },
   {
    "box": {
     "id": "voice-adc",
     "maxclass": "newobj",
     "patching_rect": [
      820,
      250,
      100,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "signal",
      "signal"
     ],
     "text": "adc~ 15 16",
     "varname": "voice_adc"
    }
   },
   {
    "box": {
     "id": "voice-sum",
     "maxclass": "newobj",
     "patching_rect": [
      820,
      282,
      40,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "+~"
    }
   },
   {
    "box": {
     "id": "voice-half",
     "maxclass": "newobj",
     "patching_rect": [
      820,
      312,
      55,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "*~ 0.5"
    }
   },
   {
    "box": {
     "id": "voice-input-meter",
     "maxclass": "meter~",
     "patching_rect": [
      895,
      312,
      65,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ]
    }
   },
   {
    "box": {
     "id": "voice-sigmund",
     "maxclass": "newobj",
     "patching_rect": [
      820,
      350,
      130,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "float",
      "float"
     ],
     "text": "sigmund~ pitch env",
     "varname": "voice_sigmund"
    }
   },
   {
    "box": {
     "id": "voice-zerox",
     "maxclass": "newobj",
     "patching_rect": [
      1145,
      350,
      60,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "signal",
      "signal"
     ],
     "text": "zerox~"
    }
   },
   {
    "box": {
     "id": "voice-pitch-normalize",
     "maxclass": "newobj",
     "patching_rect": [
      820,
      390,
      285,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr ($f1 < 0.) * -1. + ($f1 >= 0.) * min(127.\\, max(0.\\, $f1))"
    }
   },
   {
    "box": {
     "id": "voice-pitch-store",
     "maxclass": "newobj",
     "patching_rect": [
      820,
      420,
      45,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "f -1."
    }
   },
   {
    "box": {
     "id": "voice-env-offset-add",
     "maxclass": "newobj",
     "patching_rect": [
      975,
      390,
      65,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "+ -100."
    }
   },
   {
    "box": {
     "id": "voice-env-offset-load",
     "maxclass": "newobj",
     "patching_rect": [
      975,
      420,
      100,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "loadmess -100."
    }
   },
   {
    "box": {
     "id": "voice-env-offset-number",
     "maxclass": "flonum",
     "patching_rect": [
      1085,
      420,
      60,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      "bang"
     ],
     "format": 6,
     "parameter_enable": 1,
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
     "patching_rect": [
      1150,
      420,
      190,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Editable env dBFS offset"
    }
   },
   {
    "box": {
     "id": "voice-loudness-clip",
     "maxclass": "newobj",
     "patching_rect": [
      975,
      450,
      95,
      22
     ],
     "numinlets": 3,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "clip -120. 6."
    }
   },
   {
    "box": {
     "id": "voice-loudness-store",
     "maxclass": "newobj",
     "patching_rect": [
      975,
      480,
      55,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "f -120."
    }
   },
   {
    "box": {
     "id": "voice-rms-average",
     "maxclass": "newobj",
     "patching_rect": [
      1580,
      790,
      150,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "average~ 192000 @mode rms"
    }
   },
   {
    "box": {
     "id": "voice-rms-snapshot",
     "maxclass": "newobj",
     "patching_rect": [
      1580,
      820,
      75,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "snapshot~"
    }
   },
   {
    "box": {
     "id": "voice-rms-dbfs",
     "maxclass": "newobj",
     "patching_rect": [
      1580,
      850,
      280,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr 20. * log10(max($f1\\, 0.000001))"
    }
   },
   {
    "box": {
     "id": "voice-rms-loudness-note",
     "maxclass": "comment",
     "patching_rect": [
      1580,
      880,
      520,
      38
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Output-tap loudness: 125 ms RMS amplitude → 20·log10(max(RMS, 1e-6)) dBFS, clipped to -120..6.",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "voice-env-dbfs-store",
     "maxclass": "newobj",
     "patching_rect": [
      1085,
      480,
      55,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "f -120."
    }
   },
   {
    "box": {
     "id": "voice-env-dbfs-display",
     "maxclass": "flonum",
     "patching_rect": [
      1085,
      510,
      60,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      "bang"
     ],
     "format": 6,
     "parameter_enable": 1,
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
     "patching_rect": [
      1150,
      540,
      105,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "loadmess -120."
    }
   },
   {
    "box": {
     "id": "voice-env-dbfs-display-label",
     "maxclass": "comment",
     "patching_rect": [
      1150,
      510,
      190,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "dBFS (display only)"
    }
   },
   {
    "box": {
     "id": "voice-onset-frame-order",
     "maxclass": "newobj",
     "patching_rect": [
      975,
      525,
      55,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "float",
      "bang"
     ],
     "text": "t f b"
    }
   },
   {
    "box": {
     "id": "voice-onset-floor",
     "maxclass": "newobj",
     "patching_rect": [
      975,
      555,
      45,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "f -120."
    }
   },
   {
    "box": {
     "id": "voice-onset-threshold-number",
     "maxclass": "flonum",
     "patching_rect": [
      1080,
      525,
      60,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      "bang"
     ],
     "format": 6,
     "parameter_enable": 1,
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
     "patching_rect": [
      1080,
      555,
      90,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "loadmess 6."
    }
   },
   {
    "box": {
     "id": "voice-onset-threshold-label",
     "maxclass": "comment",
     "patching_rect": [
      1145,
      525,
      210,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Editable rise dB (default 6)"
    }
   },
   {
    "box": {
     "id": "voice-onset-env-order",
     "maxclass": "newobj",
     "patching_rect": [
      975,
      585,
      50,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "float",
      "float"
     ],
     "text": "t f f"
    }
   },
   {
    "box": {
     "id": "voice-onset-current",
     "maxclass": "newobj",
     "patching_rect": [
      975,
      615,
      55,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "f -120."
    }
   },
   {
    "box": {
     "id": "voice-onset-detect-order",
     "maxclass": "newobj",
     "patching_rect": [
      1045,
      585,
      50,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "float",
      "bang"
     ],
     "text": "t f b"
    }
   },
   {
    "box": {
     "id": "voice-onset-detect-inputs",
     "maxclass": "newobj",
     "patching_rect": [
      1045,
      615,
      100,
      22
     ],
     "numinlets": 3,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "pack f f f"
    }
   },
   {
    "box": {
     "id": "voice-onset-rise-test",
     "maxclass": "newobj",
     "patching_rect": [
      1045,
      645,
      180,
      22
     ],
     "numinlets": 3,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr ($f1 - $f2) > $f3"
    }
   },
   {
    "box": {
     "id": "voice-onset-floor-inputs",
     "maxclass": "newobj",
     "patching_rect": [
      1265,
      585,
      75,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "pack f f"
    }
   },
   {
    "box": {
     "id": "voice-onset-floor-next",
     "maxclass": "newobj",
     "patching_rect": [
      1265,
      615,
      180,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr min($f1\\, $f2 + 1.)"
    }
   },
   {
    "box": {
     "id": "voice-onset-floor-label",
     "maxclass": "comment",
     "patching_rect": [
      1465,
      615,
      430,
      38
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Floor follows falls immediately and rises 1 dB per 125 ms frame; onset resets it to the current envelope.",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "voice-onset-select",
     "maxclass": "newobj",
     "patching_rect": [
      1045,
      675,
      50,
      22
     ],
     "numinlets": 2,
     "numoutlets": 2,
     "outlettype": [
      "bang",
      ""
     ],
     "text": "sel 1"
    }
   },
   {
    "box": {
     "id": "voice-onset-one",
     "maxclass": "message",
     "patching_rect": [
      1045,
      705,
      35,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "1"
    }
   },
   {
    "box": {
     "id": "voice-onset-hold",
     "maxclass": "newobj",
     "patching_rect": [
      1045,
      735,
      80,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "speedlim 80"
    }
   },
   {
    "box": {
     "id": "voice-onset-latch",
     "maxclass": "newobj",
     "patching_rect": [
      1045,
      765,
      45,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "int"
     ],
     "text": "i 0",
     "varname": "voice_onset_latch"
    }
   },
   {
    "box": {
     "id": "voice-crossings-average",
     "maxclass": "newobj",
     "patching_rect": [
      1145,
      390,
      120,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "average~ 192000",
     "varname": "voice_crossings_frame_average"
    }
   },
   {
    "box": {
     "id": "voice-snapshot",
     "maxclass": "newobj",
     "patching_rect": [
      1145,
      420,
      75,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "snapshot~"
    }
   },
   {
    "box": {
     "id": "voice-brightness-inputs",
     "maxclass": "newobj",
     "patching_rect": [
      1145,
      450,
      75,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "pak f f"
    }
   },
   {
    "box": {
     "id": "voice-brightness-rate",
     "maxclass": "newobj",
     "patching_rect": [
      1145,
      480,
      180,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr $f1 * $f2 / 2."
    }
   },
   {
    "box": {
     "id": "voice-brightness-clip",
     "maxclass": "newobj",
     "patching_rect": [
      1145,
      510,
      100,
      22
     ],
     "numinlets": 3,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "clip 0. 24000."
    }
   },
   {
    "box": {
     "id": "voice-brightness-window-samples",
     "maxclass": "newobj",
     "patching_rect": [
      1580,
      390,
      150,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr int($f1 * 0.125)"
    }
   },
   {
    "box": {
     "id": "voice-brightness-accumulation-label",
     "maxclass": "comment",
     "patching_rect": [
      1580,
      450,
      520,
      38
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "zerox~ right outlet emits positive unit impulses; average~'s default bipolar mode averages crossings over 0.125 × sample-rate samples. Frequency = mean/sample × sample rate / 2.",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "voice-metro",
     "maxclass": "newobj",
     "patching_rect": [
      1320,
      950,
      80,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "bang"
     ],
     "text": "metro 125",
     "varname": "voice_metro"
    }
   },
   {
    "box": {
     "id": "voice-sample-order",
     "maxclass": "newobj",
     "patching_rect": [
      1320,
      980,
      100,
      22
     ],
     "numinlets": 1,
     "numoutlets": 5,
     "outlettype": [
      "bang",
      "bang",
      "bang",
      "bang",
      "bang"
     ],
     "text": "t b b b b b"
    }
   },
   {
    "box": {
     "id": "voice-rms-sample-order",
     "maxclass": "newobj",
     "patching_rect": [
      1430,
      980,
      50,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "bang",
      "bang"
     ],
     "text": "t b b"
    }
   },
   {
    "box": {
     "id": "voice-pitch-env-order",
     "maxclass": "newobj",
     "patching_rect": [
      1320,
      1010,
      50,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "bang",
      "bang"
     ],
     "text": "t b b"
    }
   },
   {
    "box": {
     "id": "voice-counter",
     "maxclass": "newobj",
     "patching_rect": [
      1320,
      1040,
      150,
      22
     ],
     "numinlets": 5,
     "numoutlets": 4,
     "outlettype": [
      "int",
      "",
      "",
      "int"
     ],
     "text": "counter 1 2147483647",
     "varname": "voice_sequence"
    }
   },
   {
    "box": {
     "id": "voice-source-constant",
     "maxclass": "newobj",
     "patching_rect": [
      1480,
      1040,
      95,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "loadmess 1"
    }
   },
   {
    "box": {
     "id": "voice-feature-pack",
     "maxclass": "newobj",
     "patching_rect": [
      1320,
      1070,
      165,
      22
     ],
     "numinlets": 7,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "pack i i f f i f f",
     "varname": "voice_feature_pack"
    }
   },
   {
    "box": {
     "id": "voice-send-order",
     "maxclass": "newobj",
     "patching_rect": [
      1320,
      1100,
      45,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "bang",
      ""
     ],
     "text": "t b l"
    }
   },
   {
    "box": {
     "id": "voice-prepend",
     "maxclass": "newobj",
     "patching_rect": [
      1320,
      1130,
      190,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "prepend /euterpe/features",
     "varname": "voice_osc_prepend"
    }
   },
   {
    "box": {
     "id": "voice-monitor-gate",
     "maxclass": "newobj",
     "patching_rect": [
      1320,
      1160,
      55,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "gate 1"
    }
   },
   {
    "box": {
     "id": "voice-monitor-close-on-load",
     "maxclass": "newobj",
     "patching_rect": [
      1540,
      1160,
      85,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "loadmess 0"
    }
   },
   {
    "box": {
     "id": "voice-onset-reset",
     "maxclass": "message",
     "patching_rect": [
      1540,
      1100,
      35,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "0"
    }
   },
   {
    "box": {
     "id": "voice-onset-read-reset-order",
     "maxclass": "newobj",
     "patching_rect": [
      1590,
      1100,
      50,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "bang",
      "bang"
     ],
     "text": "t b b"
    }
   },
   {
    "box": {
     "id": "voice-salience-pair",
     "maxclass": "newobj",
     "patching_rect": [
      975,
      875,
      110,
      22
     ],
     "numinlets": 4,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "pack f f f f"
    }
   },
   {
    "box": {
     "id": "voice-salience-gate-number",
     "maxclass": "flonum",
     "patching_rect": [
      1300,
      875,
      60,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      "bang"
     ],
     "format": 6,
     "parameter_enable": 1,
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
     "patching_rect": [
      1300,
      905,
      100,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "loadmess -60."
    }
   },
   {
    "box": {
     "id": "voice-salience-gate-label",
     "maxclass": "comment",
     "patching_rect": [
      1365,
      875,
      300,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Editable salience floor (default -60 dBFS)"
    }
   },
   {
    "box": {
     "id": "voice-pitch-stability-order",
     "maxclass": "newobj",
     "patching_rect": [
      975,
      805,
      90,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "float",
      "float"
     ],
     "text": "t f f"
    }
   },
   {
    "box": {
     "id": "voice-pitch-change",
     "maxclass": "newobj",
     "patching_rect": [
      975,
      905,
      45,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "int"
     ],
     "text": "-"
    }
   },
   {
    "box": {
     "id": "voice-pitch-change-initial",
     "maxclass": "newobj",
     "patching_rect": [
      1030,
      905,
      95,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "loadmess -1."
    }
   },
   {
    "box": {
     "id": "voice-salience",
     "maxclass": "newobj",
     "patching_rect": [
      975,
      935,
      430,
      22
     ],
     "numinlets": 4,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr ($f1 >= 0. && $f2 >= $f3) * max(0.\\, 1. - (abs($f4) / 0.5))"
    }
   },
   {
    "box": {
     "id": "lottery-ortf-clean",
     "maxclass": "newobj",
     "patching_rect": [
      20,
      1540,
      170,
      22
     ],
     "numinlets": 6,
     "numoutlets": 3,
     "outlettype": [
      "signal",
      "signal",
      "signal"
     ],
     "text": "euterpe_ortf_clean",
     "varname": "lottery_pitch_ortf_clean"
    }
   },
   {
    "box": {
     "id": "lottery-clean-mono-sum",
     "maxclass": "newobj",
     "patching_rect": [
      210,
      1540,
      40,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "+~"
    }
   },
   {
    "box": {
     "id": "lottery-clean-mono-half",
     "maxclass": "newobj",
     "patching_rect": [
      260,
      1570,
      55,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "*~ 0.5"
    }
   },
   {
    "box": {
     "id": "lottery-clean-pitch-lowpass",
     "maxclass": "newobj",
     "patching_rect": [
      330,
      1570,
      115,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "onepole~ 0.0026179909"
    }
   },
   {
    "box": {
     "id": "lottery-clean-pitch-highpass",
     "maxclass": "newobj",
     "patching_rect": [
      455,
      1570,
      40,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "-~"
    }
   },
   {
    "box": {
     "id": "lottery-clean-reference-rms-left",
     "maxclass": "newobj",
     "patching_rect": [
      20,
      1610,
      180,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "average~ 24000 @mode rms"
    }
   },
   {
    "box": {
     "id": "lottery-clean-reference-snapshot-left",
     "maxclass": "newobj",
     "patching_rect": [
      210,
      1610,
      70,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "snapshot~"
    }
   },
   {
    "box": {
     "id": "lottery-clean-reference-threshold-left",
     "maxclass": "newobj",
     "patching_rect": [
      290,
      1610,
      125,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "int"
     ],
     "text": "> 0.000316227766"
    }
   },
   {
    "box": {
     "id": "lottery-clean-reference-rms-right",
     "maxclass": "newobj",
     "patching_rect": [
      440,
      1610,
      180,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "text": "average~ 24000 @mode rms"
    }
   },
   {
    "box": {
     "id": "lottery-clean-reference-snapshot-right",
     "maxclass": "newobj",
     "patching_rect": [
      630,
      1610,
      70,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "snapshot~"
    }
   },
   {
    "box": {
     "id": "lottery-clean-reference-threshold-right",
     "maxclass": "newobj",
     "patching_rect": [
      710,
      1610,
      125,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "int"
     ],
     "text": "> 0.000316227766"
    }
   },
   {
    "box": {
     "id": "lottery-clean-reference-healthy",
     "maxclass": "newobj",
     "patching_rect": [
      850,
      1610,
      105,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr $i1 || $i2"
    }
   },
   {
    "box": {
     "id": "lottery-clean-health-poll",
     "maxclass": "newobj",
     "patching_rect": [
      20,
      1650,
      75,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "bang"
     ],
     "text": "metro 100"
    }
   },
   {
    "box": {
     "id": "lottery-clean-dspstate",
     "maxclass": "newobj",
     "patching_rect": [
      20,
      1690,
      75,
      22
     ],
     "numinlets": 1,
     "numoutlets": 4,
     "outlettype": [
      "int",
      "float",
      "int",
      "int"
     ],
     "text": "dspstate~"
    }
   },
   {
    "box": {
     "id": "lottery-clean-dsp-rate-valid",
     "maxclass": "newobj",
     "patching_rect": [
      110,
      1690,
      65,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "int"
     ],
     "text": "== 48000"
    }
   },
   {
    "box": {
     "id": "lottery-clean-dsp-ready-condition",
     "maxclass": "newobj",
     "patching_rect": [
      190,
      1690,
      110,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr $i1 && $i2"
    }
   },
   {
    "box": {
     "id": "lottery-clean-dsp-ready-change",
     "maxclass": "newobj",
     "patching_rect": [
      310,
      1690,
      55,
      22
     ],
     "numinlets": 1,
     "numoutlets": 3,
     "outlettype": [
      "int",
      "bang",
      "bang"
     ],
     "text": "change"
    }
   },
   {
    "box": {
     "id": "lottery-clean-dsp-ready-select",
     "maxclass": "newobj",
     "patching_rect": [
      380,
      1690,
      55,
      22
     ],
     "numinlets": 3,
     "numoutlets": 3,
     "outlettype": [
      "bang",
      "bang",
      ""
     ],
     "text": "sel 0 1"
    }
   },
   {
    "box": {
     "id": "lottery-clean-dsp-stop-order",
     "maxclass": "newobj",
     "patching_rect": [
      450,
      1720,
      45,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "bang",
      "bang"
     ],
     "text": "t b b"
    }
   },
   {
    "box": {
     "id": "lottery-clean-dsp-stop-delay",
     "maxclass": "message",
     "patching_rect": [
      510,
      1720,
      40,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "stop"
    }
   },
   {
    "box": {
     "id": "lottery-clean-dsp-not-ready",
     "maxclass": "message",
     "patching_rect": [
      560,
      1740,
      30,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "0"
    }
   },
   {
    "box": {
     "id": "lottery-clean-dsp-ready-delay",
     "maxclass": "newobj",
     "patching_rect": [
      620,
      1690,
      70,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "bang"
     ],
     "text": "delay 2000"
    }
   },
   {
    "box": {
     "id": "lottery-clean-dsp-ready",
     "maxclass": "message",
     "patching_rect": [
      700,
      1690,
      30,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "1"
    }
   },
   {
    "box": {
     "id": "lottery-clean-valid-snapshot",
     "maxclass": "newobj",
     "patching_rect": [
      800,
      1650,
      70,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "text": "snapshot~"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-source-toggle",
     "maxclass": "toggle",
     "patching_rect": [
      20,
      1760,
      24,
      24
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "int"
     ],
     "presentation": 1,
     "presentation_rect": [
      99,
      485,
      24,
      24
     ],
     "parameter_enable": 1,
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_enum": [
        "off",
        "on"
       ],
       "parameter_longname": "lottery_pitch_source_cleaned",
       "parameter_mmax": 1,
       "parameter_modmode": 0,
       "parameter_shortname": "lottery_pitch_source_cleaned",
       "parameter_type": 2
      }
     },
     "varname": "lottery_pitch_source_cleaned"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-source-label",
     "maxclass": "comment",
     "patching_rect": [
      55,
      1760,
      180,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Pitch src",
     "presentation": 1,
     "presentation_rect": [
      99,
      462,
      60,
      20
     ]
    }
   },
   {
    "box": {
     "id": "lottery-pitch-effective-indicator",
     "maxclass": "live.tab",
     "patching_rect": [
      330,
      1760,
      85,
      22
     ],
     "numinlets": 1,
     "numoutlets": 3,
     "outlettype": [
      "",
      "",
      "float"
     ],
     "ignoreclick": 1,
     "num_lines_presentation": 2,
     "parameter_enable": 1,
     "presentation": 1,
     "presentation_rect": [
      123,
      484,
      86,
      26
     ],
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_enum": [
        "cleaned",
        "raw"
       ],
       "parameter_longname": "lottery-pitch-effective-source",
       "parameter_mmax": 1,
       "parameter_modmode": 0,
       "parameter_shortname": "pitch effective",
       "parameter_type": 2,
       "parameter_unitstyle": 9
      }
     },
     "varname": "lottery_pitch_effective_source"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-source-map",
     "maxclass": "newobj",
     "patching_rect": [
      800,
      1690,
      155,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr 2 - ($i1 && $i2)"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-source-pair",
     "maxclass": "newobj",
     "patching_rect": [
      980,
      1690,
      70,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "pak 0 0"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-source-unpack",
     "maxclass": "newobj",
     "patching_rect": [
      1065,
      1690,
      75,
      22
     ],
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "int",
      "int"
     ],
     "text": "unpack i i"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-effective-tab-value",
     "maxclass": "newobj",
     "patching_rect": [
      1150,
      1690,
      90,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "expr $i1 - 1"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-loadbang",
     "maxclass": "newobj",
     "patching_rect": [
      20,
      1720,
      60,
      22
     ],
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "bang"
     ],
     "text": "loadbang"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-clean-default",
     "maxclass": "message",
     "patching_rect": [
      90,
      1720,
      30,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "1"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-valid-default",
     "maxclass": "message",
     "patching_rect": [
      130,
      1720,
      30,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "0"
    }
   },
   {
    "box": {
     "id": "lottery-clean-reference-health-default",
     "maxclass": "message",
     "patching_rect": [
      170,
      1720,
      30,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "0"
    }
   },
   {
    "box": {
     "id": "lottery-clean-dsp-health-default",
     "maxclass": "message",
     "patching_rect": [
      210,
      1720,
      30,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "0"
    }
   },
   {
    "box": {
     "id": "lottery-clean-health-poll-start",
     "maxclass": "message",
     "patching_rect": [
      250,
      1720,
      30,
      22
     ],
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "text": "1"
    }
   },
   {
    "box": {
     "id": "lottery-pitch-clean-path-note",
     "maxclass": "comment",
     "patching_rect": [
      1050,
      1720,
      840,
      58
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "PITCH ONLY: this euterpe_ortf_clean instance uses the existing Program Bus Output tap on 13/14 (adc~ 15 16) as its reference. The recorded/capture cleanup path's 9/10 reference contract is separate and remains untouched/disconnected. Reference health is either 500 ms L/R RMS > -70 dBFS; processor readiness requires DSP at 48 kHz for 2 s. Nominal pfft~ delay is about 4096 samples (~85 ms) and is unmeasured; 125 ms pitch frames and seconds-long evidence make it acceptable for pitch only. Cleaned audio feeds sigmund~ only.",
     "linecount": 3
    }
   },
   {
    "box": {
     "id": "udp-sender",
     "maxclass": "newobj",
     "patching_rect": [
      700,
      1285,
      190,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "udpsend 127.0.0.1 9001",
     "varname": "shared_loopback_udp_sender"
    }
   },
   {
    "box": {
     "id": "osc-print",
     "maxclass": "newobj",
     "patching_rect": [
      700,
      1320,
      190,
      22
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "print euterpe-features"
    }
   },
   {
    "box": {
     "id": "osc-contract-note",
     "maxclass": "comment",
     "patching_rect": [
      20,
      1370,
      1750,
      38
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Each source emits /euterpe/features with seq, source, loudness dB, brightness Hz, onset 0/1, pitch MIDI (-1 unpitched), salience 0–1. 125 ms/source = 16 datagrams/s total.",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "analysis-method-note",
     "maxclass": "comment",
     "patching_rect": [
      20,
      1410,
      1750,
      38
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Both sources use 125 ms RMS amplitude → 20·log10(max(RMS, 1e-6)) dBFS, clipped −120..6. Lottery In RMS/onset/brightness/pitch use the selected mic after analysis-only 20 Hz DC blocking; editable mic correction defaults to 0 dB. Salience is pitch stability and remains gated below -60 dBFS.",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "brightness-onset-note",
     "maxclass": "comment",
     "patching_rect": [
      20,
      1450,
      1750,
      38
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "zerox~ right outlet emits positive unit impulses; average~ defaults to bipolar mean over 0.125 × sample-rate samples. Brightness = mean crossings/sample × sample rate / 2, clipped 0..24000 Hz. Onset compares dBFS to a short-term floor on every envelope event, editable +6 dB default, speedlim 80 ms, then a per-frame latch.",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "sigmund-env-calibration-note",
     "maxclass": "comment",
     "patching_rect": [
      20,
      1490,
      1750,
      38
     ],
     "numinlets": 1,
     "numoutlets": 0,
     "text": "Lottery In sigmund~ is used for pitch only; its pitch store resets after each 125 ms frame read, so a prior estimate cannot persist indefinitely. Source 1 env remains unchanged; both loudness paths use RMS.",
     "linecount": 2
    }
   },
   {
    "box": {
     "id": "st-unpack",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 9,
     "outlettype": [
      "int",
      "float",
      "int",
      "int",
      "int",
      "int",
      "int",
      "int",
      "int"
     ],
     "patching_rect": [
      1827.0,
      173.0,
      330.0,
      22.0
     ],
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
     "outlettype": [
      "",
      "",
      "float"
     ],
     "parameter_enable": 1,
     "patching_rect": [
      1827.0,
      223.0,
      420.0,
      24.0
     ],
     "presentation": 1,
     "presentation_rect": [
      246.0,
      316.0,
      443.0,
      39.0
     ],
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_enum": [
        "Kleros",
        "Mnemosyne",
        "Auguries",
        "Fearful Symmetry",
        "A Grain of Sand"
       ],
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
     "outlettype": [
      "",
      "float"
     ],
     "parameter_enable": 1,
     "patching_rect": [
      1827.0,
      263.0,
      200.0,
      41.0
     ],
     "presentation": 1,
     "presentation_rect": [
      246.0,
      358.0,
      443.0,
      41.0
     ],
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
     "outlettype": [
      ""
     ],
     "parameter_enable": 1,
     "patching_rect": [
      1887.0,
      323.0,
      24.0,
      24.0
     ],
     "presentation": 1,
     "presentation_rect": [
      246.0,
      407.0,
      47.0,
      39.0
     ],
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_enum": [
        "off",
        "on"
       ],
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
     "outlettype": [
      ""
     ],
     "parameter_enable": 1,
     "patching_rect": [
      1927.0,
      323.0,
      24.0,
      24.0
     ],
     "presentation": 1,
     "presentation_rect": [
      316.0,
      407.0,
      47.0,
      39.0
     ],
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_enum": [
        "off",
        "on"
       ],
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
     "outlettype": [
      ""
     ],
     "parameter_enable": 1,
     "patching_rect": [
      1967.0,
      323.0,
      24.0,
      24.0
     ],
     "presentation": 1,
     "presentation_rect": [
      386.0,
      407.0,
      47.0,
      39.0
     ],
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_enum": [
        "off",
        "on"
       ],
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
     "outlettype": [
      ""
     ],
     "parameter_enable": 1,
     "patching_rect": [
      2007.0,
      323.0,
      24.0,
      24.0
     ],
     "presentation": 1,
     "presentation_rect": [
      456.0,
      407.0,
      47.0,
      39.0
     ],
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_enum": [
        "off",
        "on"
       ],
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
     "outlettype": [
      ""
     ],
     "parameter_enable": 1,
     "patching_rect": [
      2047.0,
      323.0,
      24.0,
      24.0
     ],
     "presentation": 1,
     "presentation_rect": [
      526.0,
      407.0,
      47.0,
      39.0
     ],
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_enum": [
        "off",
        "on"
       ],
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
     "outlettype": [
      ""
     ],
     "parameter_enable": 1,
     "patching_rect": [
      2087.0,
      323.0,
      24.0,
      24.0
     ],
     "presentation": 1,
     "presentation_rect": [
      596.0,
      407.0,
      47.0,
      39.0
     ],
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_enum": [
        "off",
        "on"
       ],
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
     "patching_rect": [
      1887.0,
      353.0,
      360.0,
      33.0
     ],
     "presentation": 1,
     "presentation_rect": [
      246.0,
      451.0,
      443.0,
      20.0
     ],
     "text": "frozen           silenced         ending        LLM stale      runaway       self-echo"
    }
   },
   {
    "box": {
     "id": "st-pc-none",
     "maxclass": "newobj",
     "numinlets": 2,
     "numoutlets": 2,
     "outlettype": [
      "bang",
      ""
     ],
     "patching_rect": [
      2127.0,
      223.0,
      45.0,
      22.0
     ],
     "text": "sel -1"
    }
   },
   {
    "box": {
     "id": "st-pc-dash",
     "maxclass": "message",
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      2127.0,
      253.0,
      30.0,
      22.0
     ],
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
     "outlettype": [
      "",
      "",
      "float"
     ],
     "parameter_enable": 1,
     "patching_rect": [
      1904.0,
      389.0,
      300.0,
      24.0
     ],
     "presentation": 1,
     "presentation_rect": [
      246.0,
      471.0,
      443.0,
      39.0
     ],
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_enum": [
        "C",
        "C#",
        "D",
        "D#",
        "E",
        "F",
        "F#",
        "G",
        "G#",
        "A",
        "A#",
        "B",
        "–"
       ],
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
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1625.0,
      65.0,
      72.0,
      22.0
     ],
     "text": "prepend set"
    }
   },
   {
    "box": {
     "id": "obj-8",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      1618.0,
      98.0,
      307.0,
      20.0
     ],
     "presentation": 1,
     "presentation_rect": [
      247.0,
      527.0,
      307.0,
      20.0
     ],
     "text": "/euterpe/features 12979 0 -39.21 460.00 0 -1.00 0.00"
    }
   },
   {
    "box": {
     "id": "obj-5",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 3,
     "outlettype": [
      "",
      "",
      "int"
     ],
     "patching_rect": [
      1630.0,
      34.5,
      50.0,
      22.0
     ],
     "text": "console"
    }
   }
  ],
  "lines": [
   {
    "patchline": {
     "source": [
      "obj-12",
      0
     ],
     "destination": [
      "obj-1",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "master-toggle-on-load",
      0
     ],
     "destination": [
      "obj-12",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-1",
      0
     ],
     "destination": [
      "obj-3",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-1",
      1
     ],
     "destination": [
      "obj-2",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-3",
      2
     ],
     "destination": [
      "dsp-start",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-3",
      1
     ],
     "destination": [
      "master-toggle",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-3",
      1
     ],
     "destination": [
      "monitor-toggle",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-3",
      0
     ],
     "destination": [
      "iac-subpatch",
      5
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-2",
      2
     ],
     "destination": [
      "iac-subpatch",
      5
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-2",
      1
     ],
     "destination": [
      "master-toggle",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-2",
      1
     ],
     "destination": [
      "monitor-toggle",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-2",
      0
     ],
     "destination": [
      "dsp-stop",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-18",
      0
     ],
     "destination": [
      "mira-pad-prev-one",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "mira-pad-prev-one",
      0
     ],
     "destination": [
      "obj-17",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-20",
      0
     ],
     "destination": [
      "mira-pad-next-one",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "mira-pad-next-one",
      0
     ],
     "destination": [
      "obj-17",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-21",
      0
     ],
     "destination": [
      "mira-pad-sparser-one",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "mira-pad-sparser-one",
      0
     ],
     "destination": [
      "obj-17",
      3
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-22",
      0
     ],
     "destination": [
      "mira-pad-denser-one",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "mira-pad-denser-one",
      0
     ],
     "destination": [
      "obj-17",
      2
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-24",
      0
     ],
     "destination": [
      "mira-pad-speak-one",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "mira-pad-speak-one",
      0
     ],
     "destination": [
      "obj-17",
      4
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-28",
      0
     ],
     "destination": [
      "mira-pad-capture-one",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "mira-pad-capture-one",
      0
     ],
     "destination": [
      "obj-17",
      5
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-30",
      0
     ],
     "destination": [
      "mira-pad-end-one",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "mira-pad-end-one",
      0
     ],
     "destination": [
      "obj-17",
      8
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-33",
      0
     ],
     "destination": [
      "obj-17",
      6
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-23",
      0
     ],
     "destination": [
      "obj-17",
      7
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "dsp-rate-on-load",
      0
     ],
     "destination": [
      "dsp-rate-48000",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "iac-subpatch",
      1
     ],
     "destination": [
      "meso-status-outlet",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "iac-subpatch",
      0
     ],
     "destination": [
      "capture-subpatch",
      2
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "iac-subpatch",
      2
     ],
     "destination": [
      "sampler-blackhole-dac",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "iac-subpatch",
      3
     ],
     "destination": [
      "sampler-blackhole-dac",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "dsp-refresh-button",
      0
     ],
     "destination": [
      "dspstate",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "dspstate",
      1
     ],
     "destination": [
      "capture-subpatch",
      3
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-adc",
      0
     ],
     "destination": [
      "lottery-channel-1-meter",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-adc",
      1
     ],
     "destination": [
      "lottery-channel-2-meter",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-select-1",
      0
     ],
     "destination": [
      "lottery-selector",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-select-2",
      0
     ],
     "destination": [
      "lottery-selector",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-select-3",
      0
     ],
     "destination": [
      "lottery-selector",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-adc",
      0
     ],
     "destination": [
      "lottery-sum",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-adc",
      1
     ],
     "destination": [
      "lottery-sum",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-sum",
      0
     ],
     "destination": [
      "lottery-half",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-adc",
      0
     ],
     "destination": [
      "lottery-selector",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-adc",
      1
     ],
     "destination": [
      "lottery-selector",
      2
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-half",
      0
     ],
     "destination": [
      "lottery-selector",
      3
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-selector",
      0
     ],
     "destination": [
      "lottery-selected-meter",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-selector",
      0
     ],
     "destination": [
      "lottery-dc-lowpass",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-selector",
      0
     ],
     "destination": [
      "lottery-dc-highpass",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-dc-lowpass",
      0
     ],
     "destination": [
      "lottery-dc-highpass",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-dc-highpass",
      0
     ],
     "destination": [
      "lottery-pitch-selector",
      2
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-selector",
      0
     ],
     "destination": [
      "lottery-sigmund",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-dc-highpass",
      0
     ],
     "destination": [
      "lottery-zerox",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-sigmund",
      0
     ],
     "destination": [
      "lottery-pitch-normalize",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-normalize",
      0
     ],
     "destination": [
      "lottery-pitch-store",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-rms-dbfs",
      0
     ],
     "destination": [
      "lottery-env-offset-add",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-env-offset-load",
      0
     ],
     "destination": [
      "lottery-env-offset-number",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-env-offset-number",
      0
     ],
     "destination": [
      "lottery-env-offset-add",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-env-offset-add",
      0
     ],
     "destination": [
      "lottery-loudness-clip",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-env-offset-add",
      0
     ],
     "destination": [
      "lottery-env-dbfs-store",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-env-dbfs-display-load",
      0
     ],
     "destination": [
      "lottery-env-dbfs-display",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-loudness-clip",
      0
     ],
     "destination": [
      "lottery-loudness-store",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-env-offset-add",
      0
     ],
     "destination": [
      "lottery-onset-env-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-env-order",
      1
     ],
     "destination": [
      "lottery-onset-current",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-env-order",
      0
     ],
     "destination": [
      "lottery-onset-detect-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-detect-order",
      1
     ],
     "destination": [
      "lottery-onset-floor",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-floor",
      0
     ],
     "destination": [
      "lottery-onset-detect-inputs",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-detect-order",
      0
     ],
     "destination": [
      "lottery-onset-detect-inputs",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-threshold-load",
      0
     ],
     "destination": [
      "lottery-onset-threshold-number",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-threshold-number",
      0
     ],
     "destination": [
      "lottery-onset-detect-inputs",
      2
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-detect-inputs",
      0
     ],
     "destination": [
      "lottery-onset-rise-test",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-frame-order",
      1
     ],
     "destination": [
      "lottery-onset-floor",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-frame-order",
      0
     ],
     "destination": [
      "lottery-onset-floor-inputs",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-floor",
      0
     ],
     "destination": [
      "lottery-onset-floor-inputs",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-floor-inputs",
      0
     ],
     "destination": [
      "lottery-onset-floor-next",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-floor-next",
      0
     ],
     "destination": [
      "lottery-onset-floor",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-select",
      0
     ],
     "destination": [
      "lottery-onset-current",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-current",
      0
     ],
     "destination": [
      "lottery-onset-floor",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-rise-test",
      0
     ],
     "destination": [
      "lottery-onset-select",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-select",
      0
     ],
     "destination": [
      "lottery-onset-one",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-one",
      0
     ],
     "destination": [
      "lottery-onset-hold",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-hold",
      0
     ],
     "destination": [
      "lottery-onset-latch",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-zerox",
      1
     ],
     "destination": [
      "lottery-crossings-average",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-crossings-average",
      0
     ],
     "destination": [
      "lottery-snapshot",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-snapshot",
      0
     ],
     "destination": [
      "lottery-brightness-inputs",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-brightness-window-samples",
      0
     ],
     "destination": [
      "lottery-crossings-average",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "dspstate",
      1
     ],
     "destination": [
      "lottery-brightness-inputs",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "dspstate",
      1
     ],
     "destination": [
      "lottery-brightness-window-samples",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-brightness-inputs",
      0
     ],
     "destination": [
      "lottery-brightness-rate",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-brightness-rate",
      0
     ],
     "destination": [
      "lottery-brightness-clip",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-metro",
      0
     ],
     "destination": [
      "lottery-sample-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-sample-order",
      4
     ],
     "destination": [
      "lottery-onset-read-reset-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-read-reset-order",
      1
     ],
     "destination": [
      "lottery-onset-latch",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-read-reset-order",
      0
     ],
     "destination": [
      "lottery-onset-reset",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-latch",
      0
     ],
     "destination": [
      "lottery-feature-pack",
      4
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-sample-order",
      3
     ],
     "destination": [
      "lottery-pitch-env-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-env-order",
      2
     ],
     "destination": [
      "lottery-pitch-store",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-env-order",
      1
     ],
     "destination": [
      "lottery-env-dbfs-store",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-env-order",
      0
     ],
     "destination": [
      "lottery-pitch-reset",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-reset",
      0
     ],
     "destination": [
      "lottery-pitch-store",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-env-dbfs-store",
      0
     ],
     "destination": [
      "lottery-salience-pair",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-env-dbfs-store",
      0
     ],
     "destination": [
      "lottery-env-dbfs-display",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-env-dbfs-store",
      0
     ],
     "destination": [
      "lottery-onset-frame-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-store",
      0
     ],
     "destination": [
      "lottery-pitch-stability-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-stability-order",
      1
     ],
     "destination": [
      "lottery-pitch-change",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-stability-order",
      0
     ],
     "destination": [
      "lottery-pitch-change",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-change-initial",
      0
     ],
     "destination": [
      "lottery-pitch-change",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-change",
      0
     ],
     "destination": [
      "lottery-salience-pair",
      3
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-stability-order",
      0
     ],
     "destination": [
      "lottery-salience-pair",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-salience-gate-load",
      0
     ],
     "destination": [
      "lottery-salience-gate-number",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-salience-gate-number",
      0
     ],
     "destination": [
      "lottery-salience-pair",
      2
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-store",
      0
     ],
     "destination": [
      "lottery-feature-pack",
      5
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-salience-pair",
      0
     ],
     "destination": [
      "lottery-salience",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-salience",
      0
     ],
     "destination": [
      "lottery-feature-pack",
      6
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-sample-order",
      2
     ],
     "destination": [
      "lottery-snapshot",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-brightness-clip",
      0
     ],
     "destination": [
      "lottery-feature-pack",
      3
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-dc-highpass",
      0
     ],
     "destination": [
      "lottery-rms-average",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-brightness-window-samples",
      0
     ],
     "destination": [
      "lottery-rms-average",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-rms-average",
      0
     ],
     "destination": [
      "lottery-rms-snapshot",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-sample-order",
      1
     ],
     "destination": [
      "lottery-rms-sample-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-rms-sample-order",
      1
     ],
     "destination": [
      "lottery-rms-snapshot",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-rms-sample-order",
      0
     ],
     "destination": [
      "lottery-loudness-store",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-rms-snapshot",
      0
     ],
     "destination": [
      "lottery-rms-dbfs",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-loudness-store",
      0
     ],
     "destination": [
      "lottery-feature-pack",
      2
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-sample-order",
      0
     ],
     "destination": [
      "lottery-counter",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-counter",
      0
     ],
     "destination": [
      "lottery-feature-pack",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-source-constant",
      0
     ],
     "destination": [
      "lottery-feature-pack",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-feature-pack",
      0
     ],
     "destination": [
      "lottery-send-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-send-order",
      1
     ],
     "destination": [
      "lottery-prepend",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-reset",
      0
     ],
     "destination": [
      "lottery-onset-latch",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-select",
      0
     ],
     "destination": [
      "lottery-density-counter",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-density-counter",
      0
     ],
     "destination": [
      "lottery-density-value",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-density-clock-start",
      0
     ],
     "destination": [
      "lottery-density-clock",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-density-clock",
      0
     ],
     "destination": [
      "lottery-density-clock-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-density-clock-order",
      1
     ],
     "destination": [
      "lottery-density-value",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-density-clock-order",
      0
     ],
     "destination": [
      "lottery-density-reset",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-density-reset",
      0
     ],
     "destination": [
      "lottery-density-counter",
      2
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-density-reset",
      0
     ],
     "destination": [
      "lottery-density-value",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-adc",
      0
     ],
     "destination": [
      "capture-subpatch",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-adc",
      1
     ],
     "destination": [
      "capture-subpatch",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-adc",
      0
     ],
     "destination": [
      "voice-sum",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-adc",
      1
     ],
     "destination": [
      "voice-sum",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-sum",
      0
     ],
     "destination": [
      "voice-half",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-half",
      0
     ],
     "destination": [
      "voice-input-meter",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-half",
      0
     ],
     "destination": [
      "voice-sigmund",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-half",
      0
     ],
     "destination": [
      "voice-zerox",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-sigmund",
      0
     ],
     "destination": [
      "voice-pitch-normalize",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-pitch-normalize",
      0
     ],
     "destination": [
      "voice-pitch-store",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-sigmund",
      1
     ],
     "destination": [
      "voice-env-offset-add",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-env-offset-load",
      0
     ],
     "destination": [
      "voice-env-offset-number",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-env-offset-number",
      0
     ],
     "destination": [
      "voice-env-offset-add",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-env-offset-add",
      0
     ],
     "destination": [
      "voice-env-dbfs-store",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-env-dbfs-display-load",
      0
     ],
     "destination": [
      "voice-env-dbfs-display",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-loudness-clip",
      0
     ],
     "destination": [
      "voice-loudness-store",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-env-offset-add",
      0
     ],
     "destination": [
      "voice-onset-env-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-env-order",
      1
     ],
     "destination": [
      "voice-onset-current",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-env-order",
      0
     ],
     "destination": [
      "voice-onset-detect-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-detect-order",
      1
     ],
     "destination": [
      "voice-onset-floor",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-floor",
      0
     ],
     "destination": [
      "voice-onset-detect-inputs",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-detect-order",
      0
     ],
     "destination": [
      "voice-onset-detect-inputs",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-threshold-load",
      0
     ],
     "destination": [
      "voice-onset-threshold-number",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-threshold-number",
      0
     ],
     "destination": [
      "voice-onset-detect-inputs",
      2
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-detect-inputs",
      0
     ],
     "destination": [
      "voice-onset-rise-test",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-frame-order",
      1
     ],
     "destination": [
      "voice-onset-floor",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-frame-order",
      0
     ],
     "destination": [
      "voice-onset-floor-inputs",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-floor",
      0
     ],
     "destination": [
      "voice-onset-floor-inputs",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-floor-inputs",
      0
     ],
     "destination": [
      "voice-onset-floor-next",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-floor-next",
      0
     ],
     "destination": [
      "voice-onset-floor",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-select",
      0
     ],
     "destination": [
      "voice-onset-current",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-current",
      0
     ],
     "destination": [
      "voice-onset-floor",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-rise-test",
      0
     ],
     "destination": [
      "voice-onset-select",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-select",
      0
     ],
     "destination": [
      "voice-onset-one",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-one",
      0
     ],
     "destination": [
      "voice-onset-hold",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-hold",
      0
     ],
     "destination": [
      "voice-onset-latch",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-zerox",
      1
     ],
     "destination": [
      "voice-crossings-average",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-crossings-average",
      0
     ],
     "destination": [
      "voice-snapshot",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-snapshot",
      0
     ],
     "destination": [
      "voice-brightness-inputs",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-brightness-window-samples",
      0
     ],
     "destination": [
      "voice-crossings-average",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "dspstate",
      1
     ],
     "destination": [
      "voice-brightness-inputs",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "dspstate",
      1
     ],
     "destination": [
      "voice-brightness-window-samples",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-brightness-inputs",
      0
     ],
     "destination": [
      "voice-brightness-rate",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-brightness-rate",
      0
     ],
     "destination": [
      "voice-brightness-clip",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-metro",
      0
     ],
     "destination": [
      "voice-sample-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-sample-order",
      4
     ],
     "destination": [
      "voice-onset-read-reset-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-read-reset-order",
      1
     ],
     "destination": [
      "voice-onset-latch",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-read-reset-order",
      0
     ],
     "destination": [
      "voice-onset-reset",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-latch",
      0
     ],
     "destination": [
      "voice-feature-pack",
      4
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-sample-order",
      3
     ],
     "destination": [
      "voice-pitch-env-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-pitch-env-order",
      1
     ],
     "destination": [
      "voice-env-dbfs-store",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-pitch-env-order",
      0
     ],
     "destination": [
      "voice-pitch-store",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-env-dbfs-store",
      0
     ],
     "destination": [
      "voice-salience-pair",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-env-dbfs-store",
      0
     ],
     "destination": [
      "voice-env-dbfs-display",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-env-dbfs-store",
      0
     ],
     "destination": [
      "voice-onset-frame-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-pitch-store",
      0
     ],
     "destination": [
      "voice-pitch-stability-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-pitch-stability-order",
      1
     ],
     "destination": [
      "voice-pitch-change",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-pitch-stability-order",
      0
     ],
     "destination": [
      "voice-pitch-change",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-pitch-change-initial",
      0
     ],
     "destination": [
      "voice-pitch-change",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-pitch-change",
      0
     ],
     "destination": [
      "voice-salience-pair",
      3
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-pitch-stability-order",
      0
     ],
     "destination": [
      "voice-salience-pair",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-salience-gate-load",
      0
     ],
     "destination": [
      "voice-salience-gate-number",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-salience-gate-number",
      0
     ],
     "destination": [
      "voice-salience-pair",
      2
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-pitch-store",
      0
     ],
     "destination": [
      "voice-feature-pack",
      5
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-salience-pair",
      0
     ],
     "destination": [
      "voice-salience",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-salience",
      0
     ],
     "destination": [
      "voice-feature-pack",
      6
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-sample-order",
      2
     ],
     "destination": [
      "voice-snapshot",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-brightness-clip",
      0
     ],
     "destination": [
      "voice-feature-pack",
      3
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-half",
      0
     ],
     "destination": [
      "voice-rms-average",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-brightness-window-samples",
      0
     ],
     "destination": [
      "voice-rms-average",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-rms-average",
      0
     ],
     "destination": [
      "voice-rms-snapshot",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-sample-order",
      1
     ],
     "destination": [
      "voice-rms-sample-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-rms-sample-order",
      1
     ],
     "destination": [
      "voice-rms-snapshot",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-rms-sample-order",
      0
     ],
     "destination": [
      "voice-loudness-store",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-rms-snapshot",
      0
     ],
     "destination": [
      "voice-rms-dbfs",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-rms-dbfs",
      0
     ],
     "destination": [
      "voice-loudness-clip",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-loudness-store",
      0
     ],
     "destination": [
      "voice-feature-pack",
      2
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-sample-order",
      0
     ],
     "destination": [
      "voice-counter",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-counter",
      0
     ],
     "destination": [
      "voice-feature-pack",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-source-constant",
      0
     ],
     "destination": [
      "voice-feature-pack",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-feature-pack",
      0
     ],
     "destination": [
      "voice-send-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-send-order",
      1
     ],
     "destination": [
      "voice-prepend",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-onset-reset",
      0
     ],
     "destination": [
      "voice-onset-latch",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-adc",
      0
     ],
     "destination": [
      "lottery-clean-reference-rms-left",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-reference-rms-left",
      0
     ],
     "destination": [
      "lottery-clean-reference-snapshot-left",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-health-poll",
      0
     ],
     "destination": [
      "lottery-clean-reference-snapshot-left",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-reference-snapshot-left",
      0
     ],
     "destination": [
      "lottery-clean-reference-threshold-left",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-adc",
      1
     ],
     "destination": [
      "lottery-clean-reference-rms-right",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-reference-rms-right",
      0
     ],
     "destination": [
      "lottery-clean-reference-snapshot-right",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-health-poll",
      0
     ],
     "destination": [
      "lottery-clean-reference-snapshot-right",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-reference-snapshot-right",
      0
     ],
     "destination": [
      "lottery-clean-reference-threshold-right",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-reference-threshold-left",
      0
     ],
     "destination": [
      "lottery-clean-reference-healthy",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-reference-threshold-right",
      0
     ],
     "destination": [
      "lottery-clean-reference-healthy",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-reference-healthy",
      0
     ],
     "destination": [
      "lottery-ortf-clean",
      4
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-health-poll",
      0
     ],
     "destination": [
      "lottery-clean-dspstate",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-dspstate",
      0
     ],
     "destination": [
      "lottery-clean-dsp-ready-condition",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-dspstate",
      1
     ],
     "destination": [
      "lottery-clean-dsp-rate-valid",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-dsp-rate-valid",
      0
     ],
     "destination": [
      "lottery-clean-dsp-ready-condition",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-dsp-ready-condition",
      0
     ],
     "destination": [
      "lottery-clean-dsp-ready-change",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-dsp-ready-change",
      0
     ],
     "destination": [
      "lottery-clean-dsp-ready-select",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-dsp-ready-select",
      0
     ],
     "destination": [
      "lottery-clean-dsp-stop-order",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-dsp-ready-select",
      1
     ],
     "destination": [
      "lottery-clean-dsp-ready-delay",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-dsp-stop-order",
      1
     ],
     "destination": [
      "lottery-clean-dsp-stop-delay",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-dsp-stop-delay",
      0
     ],
     "destination": [
      "lottery-clean-dsp-ready-delay",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-dsp-stop-order",
      0
     ],
     "destination": [
      "lottery-clean-dsp-not-ready",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-dsp-not-ready",
      0
     ],
     "destination": [
      "lottery-ortf-clean",
      5
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-dsp-ready-delay",
      0
     ],
     "destination": [
      "lottery-clean-dsp-ready",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-dsp-ready",
      0
     ],
     "destination": [
      "lottery-ortf-clean",
      5
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-ortf-clean",
      2
     ],
     "destination": [
      "lottery-clean-valid-snapshot",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-health-poll",
      0
     ],
     "destination": [
      "lottery-clean-valid-snapshot",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-loadbang",
      0
     ],
     "destination": [
      "lottery-pitch-clean-default",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-loadbang",
      0
     ],
     "destination": [
      "lottery-pitch-valid-default",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-loadbang",
      0
     ],
     "destination": [
      "lottery-clean-reference-health-default",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-loadbang",
      0
     ],
     "destination": [
      "lottery-clean-dsp-health-default",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-loadbang",
      0
     ],
     "destination": [
      "lottery-clean-health-poll-start",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-clean-default",
      0
     ],
     "destination": [
      "lottery-pitch-source-toggle",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-source-toggle",
      0
     ],
     "destination": [
      "lottery-pitch-source-pair",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-valid-default",
      0
     ],
     "destination": [
      "lottery-pitch-source-pair",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-valid-snapshot",
      0
     ],
     "destination": [
      "lottery-pitch-source-pair",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-source-pair",
      0
     ],
     "destination": [
      "lottery-pitch-source-unpack",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-source-unpack",
      1
     ],
     "destination": [
      "lottery-pitch-source-map",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-source-unpack",
      0
     ],
     "destination": [
      "lottery-pitch-source-map",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-source-map",
      0
     ],
     "destination": [
      "lottery-pitch-selector",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-source-map",
      0
     ],
     "destination": [
      "lottery-pitch-effective-tab-value",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-pitch-effective-tab-value",
      0
     ],
     "destination": [
      "lottery-pitch-effective-indicator",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-reference-health-default",
      0
     ],
     "destination": [
      "lottery-ortf-clean",
      4
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-dsp-health-default",
      0
     ],
     "destination": [
      "lottery-ortf-clean",
      5
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-health-poll-start",
      0
     ],
     "destination": [
      "lottery-clean-health-poll",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-adc",
      0
     ],
     "destination": [
      "lottery-ortf-clean",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-adc",
      1
     ],
     "destination": [
      "lottery-ortf-clean",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-adc",
      0
     ],
     "destination": [
      "lottery-ortf-clean",
      2
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-adc",
      1
     ],
     "destination": [
      "lottery-ortf-clean",
      3
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-ortf-clean",
      0
     ],
     "destination": [
      "lottery-clean-mono-sum",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-ortf-clean",
      1
     ],
     "destination": [
      "lottery-clean-mono-sum",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-mono-sum",
      0
     ],
     "destination": [
      "lottery-clean-mono-half",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-mono-half",
      0
     ],
     "destination": [
      "lottery-clean-pitch-lowpass",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-mono-half",
      0
     ],
     "destination": [
      "lottery-clean-pitch-highpass",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-pitch-lowpass",
      0
     ],
     "destination": [
      "lottery-clean-pitch-highpass",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-clean-pitch-highpass",
      0
     ],
     "destination": [
      "lottery-pitch-selector",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-loudness-store",
      0
     ],
     "destination": [
      "iac-subpatch",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-brightness-clip",
      0
     ],
     "destination": [
      "iac-subpatch",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-density-value",
      0
     ],
     "destination": [
      "iac-subpatch",
      2
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-onset-latch",
      0
     ],
     "destination": [
      "iac-subpatch",
      3
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-salience",
      0
     ],
     "destination": [
      "iac-subpatch",
      4
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-prepend",
      0
     ],
     "destination": [
      "udp-sender",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-prepend",
      0
     ],
     "destination": [
      "lottery-monitor-gate",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "monitor-toggle",
      0
     ],
     "destination": [
      "lottery-monitor-gate",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-monitor-close-on-load",
      0
     ],
     "destination": [
      "lottery-monitor-gate",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "lottery-monitor-gate",
      0
     ],
     "destination": [
      "osc-print",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "master-toggle",
      0
     ],
     "destination": [
      "lottery-metro",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-prepend",
      0
     ],
     "destination": [
      "udp-sender",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-prepend",
      0
     ],
     "destination": [
      "voice-monitor-gate",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "monitor-toggle",
      0
     ],
     "destination": [
      "voice-monitor-gate",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-monitor-close-on-load",
      0
     ],
     "destination": [
      "voice-monitor-gate",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "voice-monitor-gate",
      0
     ],
     "destination": [
      "osc-print",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "master-toggle",
      0
     ],
     "destination": [
      "voice-metro",
      0
     ]
    }
   },
   {
    "patchline": {
     "destination": [
      "st-unpack",
      0
     ],
     "order": 0,
     "source": [
      "iac-subpatch",
      1
     ]
    }
   },
   {
    "patchline": {
     "destination": [
      "obj-9",
      0
     ],
     "source": [
      "obj-5",
      1
     ]
    }
   },
   {
    "patchline": {
     "destination": [
      "obj-8",
      0
     ],
     "source": [
      "obj-9",
      0
     ]
    }
   },
   {
    "patchline": {
     "destination": [
      "st-pitch",
      0
     ],
     "source": [
      "st-pc-dash",
      0
     ]
    }
   },
   {
    "patchline": {
     "destination": [
      "st-pc-dash",
      0
     ],
     "source": [
      "st-pc-none",
      0
     ]
    }
   },
   {
    "patchline": {
     "destination": [
      "st-pitch",
      0
     ],
     "source": [
      "st-pc-none",
      1
     ]
    }
   },
   {
    "patchline": {
     "destination": [
      "st-ending",
      0
     ],
     "source": [
      "st-unpack",
      4
     ]
    }
   },
   {
    "patchline": {
     "destination": [
      "st-frozen",
      0
     ],
     "source": [
      "st-unpack",
      2
     ]
    }
   },
   {
    "patchline": {
     "destination": [
      "st-index",
      0
     ],
     "source": [
      "st-unpack",
      1
     ]
    }
   },
   {
    "patchline": {
     "destination": [
      "st-macrostale",
      0
     ],
     "source": [
      "st-unpack",
      5
     ]
    }
   },
   {
    "patchline": {
     "destination": [
      "st-pc-none",
      0
     ],
     "source": [
      "st-unpack",
      8
     ]
    }
   },
   {
    "patchline": {
     "destination": [
      "st-region",
      0
     ],
     "source": [
      "st-unpack",
      0
     ]
    }
   },
   {
    "patchline": {
     "destination": [
      "st-runaway",
      0
     ],
     "source": [
      "st-unpack",
      6
     ]
    }
   },
   {
    "patchline": {
     "destination": [
      "st-selfecho",
      0
     ],
     "source": [
      "st-unpack",
      7
     ]
    }
   },
   {
    "patchline": {
     "destination": [
      "st-silenced",
      0
     ],
     "source": [
      "st-unpack",
      3
     ]
    }
   }
  ],
  "autosave": 0,
  "parameters": {
   "obj-12": [
    "live.toggle",
    "live.toggle",
    0
   ],
   "obj-23": [
    "live.toggle[1]",
    "live.toggle",
    0
   ],
   "obj-33": [
    "live.toggle[2]",
    "live.toggle",
    0
   ],
   "obj-18": [
    "live.text",
    "live.text",
    0
   ],
   "obj-20": [
    "live.text[1]",
    "live.text",
    0
   ],
   "obj-21": [
    "live.text[2]",
    "live.text",
    0
   ],
   "obj-22": [
    "live.text[3]",
    "live.text",
    0
   ],
   "obj-24": [
    "live.button",
    "live.button",
    0
   ],
   "obj-28": [
    "live.button[1]",
    "live.button",
    0
   ],
   "obj-30": [
    "live.button[2]",
    "live.button",
    0
   ],
   "master-toggle": [
    "master_send_toggle",
    "master_send_toggle",
    0
   ],
   "monitor-toggle": [
    "print_monitor_toggle",
    "print_monitor_toggle",
    0
   ],
   "dsp-refresh-button": [
    "refresh_dsp_values",
    "refresh_dsp_values",
    0
   ],
   "parameterbanks": {
    "0": {
     "index": 0,
     "name": "",
     "parameters": [
      "-",
      "-",
      "-",
      "-",
      "-",
      "-",
      "-",
      "-"
     ],
     "buttons": [
      "-",
      "-",
      "-",
      "-",
      "-",
      "-",
      "-",
      "-"
     ]
    }
   },
   "inherited_shortname": 1,
   "lottery-pitch-effective-indicator": [
    "lottery-pitch-effective-source",
    "pitch effective",
    0
   ]
  }
 }
}
