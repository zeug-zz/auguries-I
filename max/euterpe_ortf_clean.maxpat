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
      40,
      40,
      980,
      560
    ],
    "boxes": [
      {
        "box": {
          "id": "scope-note",
          "maxclass": "comment",
          "patching_rect": [
            30,
            20,
            880,
            60
          ],
          "numinlets": 1,
          "numoutlets": 0,
          "text": "Isolated cleaned ORTF processor. Connect only cleaned L/R to the existing single rolling capture ring in a later authorized patch change. No ADC, DAC, buffer, selector, raw fallback, or monitor path."
        }
      },
      {
        "box": {
          "id": "latency-note",
          "maxclass": "comment",
          "patching_rect": [
            30,
            88,
            880,
            60
          ],
          "numinlets": 1,
          "numoutlets": 0,
          "text": "pfft~ nominal delay is not a measurement. Keep processor/history-valid low through FFT padding, fresh-history warm-up, invalid samples, and until an impulse alignment is measured in this Max implementation; map capture cues with that measured delay. No sample delay is assumed here."
        }
      },
      {
        "box": {
          "id": "health-note",
          "maxclass": "comment",
          "patching_rect": [
            30,
            154,
            880,
            42
          ],
          "numinlets": 1,
          "numoutlets": 0,
          "text": "Reference-health and processor/history-valid are explicit 0/1 control messages; never infer reference health from signal level. Processor/history-valid must prove exactly 48 kHz because the persistence and smoothing coefficients are rate-specific, plus running DSP, fresh state, flushed invalid/padding frames, and measured delay. The handshake is closed until both inputs report valid."
        }
      },
      {
        "box": {
          "id": "mic-left-in",
          "maxclass": "inlet",
          "patching_rect": [
            40,
            230,
            30,
            30
          ],
          "numinlets": 0,
          "numoutlets": 1,
          "outlettype": [
            "signal"
          ],
          "index": 1,
          "comment": "Raw ORTF microphone L (processor input only)"
        }
      },
      {
        "box": {
          "id": "mic-right-in",
          "maxclass": "inlet",
          "patching_rect": [
            110,
            230,
            30,
            30
          ],
          "numinlets": 0,
          "numoutlets": 1,
          "outlettype": [
            "signal"
          ],
          "index": 2,
          "comment": "Raw ORTF microphone R (processor input only)"
        }
      },
      {
        "box": {
          "id": "reference-left-in",
          "maxclass": "inlet",
          "patching_rect": [
            180,
            230,
            30,
            30
          ],
          "numinlets": 0,
          "numoutlets": 1,
          "outlettype": [
            "signal"
          ],
          "index": 3,
          "comment": "Processed digital 9/10 reference L"
        }
      },
      {
        "box": {
          "id": "reference-right-in",
          "maxclass": "inlet",
          "patching_rect": [
            250,
            230,
            30,
            30
          ],
          "numinlets": 0,
          "numoutlets": 1,
          "outlettype": [
            "signal"
          ],
          "index": 4,
          "comment": "Processed digital 9/10 reference R"
        }
      },
      {
        "box": {
          "id": "reference-health-in",
          "maxclass": "inlet",
          "patching_rect": [
            340,
            230,
            30,
            30
          ],
          "numinlets": 0,
          "numoutlets": 1,
          "outlettype": [
            ""
          ],
          "index": 5,
          "comment": "Explicit verified reference-health message (0/1)"
        }
      },
      {
        "box": {
          "id": "processor-health-in",
          "maxclass": "inlet",
          "patching_rect": [
            430,
            230,
            30,
            30
          ],
          "numinlets": 0,
          "numoutlets": 1,
          "outlettype": [
            ""
          ],
          "index": 6,
          "comment": "Explicit processor/history/latency-ready message at verified 48 kHz (0/1)"
        }
      },
      {
        "box": {
          "id": "clean-ortf-fft",
          "maxclass": "newobj",
          "patching_rect": [
            160,
            342,
            245,
            22
          ],
          "numinlets": 5,
          "numoutlets": 2,
          "outlettype": [
            "signal",
            "signal"
          ],
          "text": "pfft~ euterpe_ortf_fft 4096 4"
        }
      },
      {
        "box": {
          "id": "clean-left-gate",
          "maxclass": "newobj",
          "patching_rect": [
            160,
            400,
            35,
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
          "id": "clean-right-gate",
          "maxclass": "newobj",
          "patching_rect": [
            260,
            400,
            35,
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
          "id": "clean-left-out",
          "maxclass": "outlet",
          "patching_rect": [
            160,
            460,
            30,
            30
          ],
          "numinlets": 1,
          "numoutlets": 0,
          "index": 1,
          "comment": "Cleaned ORTF L only"
        }
      },
      {
        "box": {
          "id": "clean-right-out",
          "maxclass": "outlet",
          "patching_rect": [
            260,
            460,
            30,
            30
          ],
          "numinlets": 1,
          "numoutlets": 0,
          "index": 2,
          "comment": "Cleaned ORTF R only"
        }
      },
      {
        "box": {
          "id": "clean-valid-out",
          "maxclass": "outlet",
          "patching_rect": [
            390,
            460,
            30,
            30
          ],
          "numinlets": 1,
          "numoutlets": 0,
          "index": 3,
          "comment": "Reference AND processor/history/latency valid"
        }
      },
      {
        "box": {
          "id": "label-note",
          "maxclass": "comment",
          "patching_rect": [
            500,
            230,
            410,
            70
          ],
          "numinlets": 1,
          "numoutlets": 0,
          "text": "Required export identity: label=cleaned; source=cleaned_ortf_residual. The later capture integration must persist these fields; this isolated processor does not write files or metadata."
        }
      },
      {
        "box": {
          "id": "reference-health-select",
          "maxclass": "newobj",
          "patching_rect": [
            330,
            280,
            55,
            22
          ],
          "numinlets": 1,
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
          "id": "reference-health-invalid-trigger",
          "maxclass": "newobj",
          "patching_rect": [
            330,
            312,
            35,
            22
          ],
          "numinlets": 1,
          "numoutlets": 1,
          "outlettype": [
            "bang"
          ],
          "text": "t b"
        }
      },
      {
        "box": {
          "id": "reference-health-zero-message",
          "maxclass": "message",
          "patching_rect": [
            330,
            344,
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
          "id": "reference-health-one-message",
          "maxclass": "message",
          "patching_rect": [
            370,
            344,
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
          "id": "processor-health-select",
          "maxclass": "newobj",
          "patching_rect": [
            440,
            280,
            55,
            22
          ],
          "numinlets": 1,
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
          "id": "processor-health-invalid-trigger",
          "maxclass": "newobj",
          "patching_rect": [
            440,
            312,
            35,
            22
          ],
          "numinlets": 1,
          "numoutlets": 1,
          "outlettype": [
            "bang"
          ],
          "text": "t b"
        }
      },
      {
        "box": {
          "id": "processor-health-zero-message",
          "maxclass": "message",
          "patching_rect": [
            440,
            344,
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
          "id": "processor-health-one-message",
          "maxclass": "message",
          "patching_rect": [
            480,
            344,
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
          "id": "health-pair",
          "maxclass": "newobj",
          "patching_rect": [
            360,
            382,
            65,
            22
          ],
          "numinlets": 2,
          "numoutlets": 1,
          "outlettype": [
            "list"
          ],
          "text": "pak 0 0"
        }
      },
      {
        "box": {
          "id": "health-pair-unpack",
          "maxclass": "newobj",
          "patching_rect": [
            360,
            414,
            70,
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
          "id": "health-combiner",
          "maxclass": "newobj",
          "patching_rect": [
            360,
            446,
            205,
            22
          ],
          "numinlets": 2,
          "numoutlets": 1,
          "outlettype": [
            "int"
          ],
          "text": "expr ($i1 == 1) && ($i2 == 1)"
        }
      },
      {
        "box": {
          "id": "combined-health-select",
          "maxclass": "newobj",
          "patching_rect": [
            360,
            478,
            55,
            22
          ],
          "numinlets": 1,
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
          "id": "health-close-order",
          "maxclass": "newobj",
          "patching_rect": [
            360,
            510,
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
          "id": "health-open-order",
          "maxclass": "newobj",
          "patching_rect": [
            430,
            510,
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
          "id": "health-close-gate-message",
          "maxclass": "message",
          "patching_rect": [
            360,
            542,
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
          "id": "health-open-gate-message",
          "maxclass": "message",
          "patching_rect": [
            400,
            542,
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
          "id": "health-close-param-message",
          "maxclass": "message",
          "patching_rect": [
            470,
            542,
            80,
            22
          ],
          "numinlets": 2,
          "numoutlets": 1,
          "outlettype": [
            ""
          ],
          "text": "health 0"
        }
      },
      {
        "box": {
          "id": "health-open-param-message",
          "maxclass": "message",
          "patching_rect": [
            560,
            542,
            80,
            22
          ],
          "numinlets": 2,
          "numoutlets": 1,
          "outlettype": [
            ""
          ],
          "text": "health 1"
        }
      },
      {
        "box": {
          "id": "health-gate-signal",
          "maxclass": "newobj",
          "patching_rect": [
            395,
            574,
            55,
            22
          ],
          "numinlets": 1,
          "numoutlets": 1,
          "outlettype": [
            "signal"
          ],
          "text": "sig~ 0."
        }
      }
    ],
    "lines": [
      {
        "patchline": {
          "source": [
            "mic-left-in",
            0
          ],
          "destination": [
            "clean-ortf-fft",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "mic-right-in",
            0
          ],
          "destination": [
            "clean-ortf-fft",
            1
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "reference-left-in",
            0
          ],
          "destination": [
            "clean-ortf-fft",
            2
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "reference-right-in",
            0
          ],
          "destination": [
            "clean-ortf-fft",
            3
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "clean-ortf-fft",
            0
          ],
          "destination": [
            "clean-left-gate",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "clean-ortf-fft",
            1
          ],
          "destination": [
            "clean-right-gate",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "clean-left-gate",
            0
          ],
          "destination": [
            "clean-left-out",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "clean-right-gate",
            0
          ],
          "destination": [
            "clean-right-out",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "reference-health-in",
            0
          ],
          "destination": [
            "reference-health-select",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "reference-health-select",
            0
          ],
          "destination": [
            "reference-health-zero-message",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "reference-health-select",
            1
          ],
          "destination": [
            "reference-health-one-message",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "reference-health-select",
            2
          ],
          "destination": [
            "reference-health-invalid-trigger",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "reference-health-invalid-trigger",
            0
          ],
          "destination": [
            "reference-health-zero-message",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "reference-health-zero-message",
            0
          ],
          "destination": [
            "health-pair",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "reference-health-one-message",
            0
          ],
          "destination": [
            "health-pair",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "processor-health-in",
            0
          ],
          "destination": [
            "processor-health-select",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "processor-health-select",
            0
          ],
          "destination": [
            "processor-health-zero-message",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "processor-health-select",
            1
          ],
          "destination": [
            "processor-health-one-message",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "processor-health-select",
            2
          ],
          "destination": [
            "processor-health-invalid-trigger",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "processor-health-invalid-trigger",
            0
          ],
          "destination": [
            "processor-health-zero-message",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "processor-health-zero-message",
            0
          ],
          "destination": [
            "health-pair",
            1
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "processor-health-one-message",
            0
          ],
          "destination": [
            "health-pair",
            1
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "health-pair",
            0
          ],
          "destination": [
            "health-pair-unpack",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "health-pair-unpack",
            1
          ],
          "destination": [
            "health-combiner",
            1
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "health-pair-unpack",
            0
          ],
          "destination": [
            "health-combiner",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "health-combiner",
            0
          ],
          "destination": [
            "combined-health-select",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "combined-health-select",
            0
          ],
          "destination": [
            "health-close-order",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "combined-health-select",
            1
          ],
          "destination": [
            "health-open-order",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "combined-health-select",
            2
          ],
          "destination": [
            "health-close-order",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "health-close-order",
            1
          ],
          "destination": [
            "health-close-gate-message",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "health-close-gate-message",
            0
          ],
          "destination": [
            "health-gate-signal",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "health-close-order",
            0
          ],
          "destination": [
            "health-close-param-message",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "health-close-param-message",
            0
          ],
          "destination": [
            "clean-ortf-fft",
            4
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "health-open-order",
            1
          ],
          "destination": [
            "health-open-param-message",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "health-open-param-message",
            0
          ],
          "destination": [
            "clean-ortf-fft",
            4
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "health-open-order",
            0
          ],
          "destination": [
            "health-open-gate-message",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "health-open-gate-message",
            0
          ],
          "destination": [
            "health-gate-signal",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "health-gate-signal",
            0
          ],
          "destination": [
            "clean-left-gate",
            1
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "health-gate-signal",
            0
          ],
          "destination": [
            "clean-right-gate",
            1
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "health-gate-signal",
            0
          ],
          "destination": [
            "clean-valid-out",
            0
          ]
        }
      }
    ]
  }
}
