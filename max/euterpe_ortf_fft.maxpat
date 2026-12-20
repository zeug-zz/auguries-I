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
      30,
      30,
      1120,
      650
    ],
    "boxes": [
      {
        "box": {
          "id": "fft-description",
          "maxclass": "comment",
          "patching_rect": [
            30,
            18,
            1000,
            42
          ],
          "numinlets": 1,
          "numoutlets": 0,
          "text": "One bounded stereo pfft stage. Inputs 1/2 are ORTF mics and 3/4 are the stereo reference; the regular message inlet in 5 drives the named Gen health Param. pfft~ owns Hann analysis, 4x overlap-add, and output framing."
        }
      },
      {
        "box": {
          "id": "fftin-mic-left",
          "maxclass": "newobj",
          "patching_rect": [
            40,
            100,
            135,
            22
          ],
          "numinlets": 0,
          "numoutlets": 3,
          "outlettype": [
            "signal",
            "signal",
            "signal"
          ],
          "text": "fftin~ 1 hanning"
        }
      },
      {
        "box": {
          "id": "fftin-mic-right",
          "maxclass": "newobj",
          "patching_rect": [
            40,
            145,
            135,
            22
          ],
          "numinlets": 0,
          "numoutlets": 3,
          "outlettype": [
            "signal",
            "signal",
            "signal"
          ],
          "text": "fftin~ 2 hanning"
        }
      },
      {
        "box": {
          "id": "fftin-reference-left",
          "maxclass": "newobj",
          "patching_rect": [
            40,
            190,
            135,
            22
          ],
          "numinlets": 0,
          "numoutlets": 3,
          "outlettype": [
            "signal",
            "signal",
            "signal"
          ],
          "text": "fftin~ 3 hanning"
        }
      },
      {
        "box": {
          "id": "fftin-reference-right",
          "maxclass": "newobj",
          "patching_rect": [
            40,
            235,
            135,
            22
          ],
          "numinlets": 0,
          "numoutlets": 3,
          "outlettype": [
            "signal",
            "signal",
            "signal"
          ],
          "text": "fftin~ 4 hanning"
        }
      },
      {
        "box": {
          "id": "health-message-in",
          "maxclass": "newobj",
          "patching_rect": [
            40,
            280,
            45,
            22
          ],
          "numinlets": 0,
          "numoutlets": 1,
          "outlettype": [
            ""
          ],
          "text": "in 5"
        }
      },
      {
        "box": {
          "id": "ortf-mask-gen",
          "maxclass": "newobj",
          "patching_rect": [
            465,
            190,
            230,
            22
          ],
          "numinlets": 9,
          "numoutlets": 4,
          "outlettype": [
            "signal",
            "signal",
            "signal",
            "signal"
          ],
          "text": "gen~ euterpe_ortf_mask"
        }
      },
      {
        "box": {
          "id": "fftout-clean-left",
          "maxclass": "newobj",
          "patching_rect": [
            820,
            155,
            135,
            22
          ],
          "numinlets": 2,
          "numoutlets": 0,
          "text": "fftout~ 1 hanning"
        }
      },
      {
        "box": {
          "id": "fftout-clean-right",
          "maxclass": "newobj",
          "patching_rect": [
            820,
            220,
            135,
            22
          ],
          "numinlets": 2,
          "numoutlets": 0,
          "text": "fftout~ 2 hanning"
        }
      },
      {
        "box": {
          "id": "health-reset-note",
          "maxclass": "comment",
          "patching_rect": [
            465,
            250,
            500,
            54
          ],
          "numinlets": 1,
          "numoutlets": 0,
          "text": "The regular in 5 message inlet forwards health 0/1 to the named Gen Param. Its default is 0; invalid frames keep resetting all frame histories and masks. Healthy zero reference remains valid and releases cuts; signal amplitude is never used as health."
        }
      },
      {
        "box": {
          "id": "algorithm-note",
          "maxclass": "comment",
          "patching_rect": [
            465,
            315,
            540,
            75
          ],
          "numinlets": 1,
          "numoutlets": 0,
          "text": "The Gen mask uses stereo reference power, locally prominent narrow peaks and their tapered ±2-bin neighborhood, 15-frame persistence at the specified 48 kHz / 4096 / 4x first-build framing, short hold, independent mic qualification, transient/excess easing, 50/200 ms smoothing, 6 dB maximum attenuation, and 3 dB L/R divergence bound. Local background uses a bounded neighbor mean rather than the offline median."
        }
      }
    ],
    "lines": [
      {
        "patchline": {
          "source": [
            "fftin-mic-left",
            0
          ],
          "destination": [
            "ortf-mask-gen",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "fftin-mic-left",
            1
          ],
          "destination": [
            "ortf-mask-gen",
            1
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "fftin-mic-right",
            0
          ],
          "destination": [
            "ortf-mask-gen",
            2
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "fftin-mic-right",
            1
          ],
          "destination": [
            "ortf-mask-gen",
            3
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "fftin-reference-left",
            0
          ],
          "destination": [
            "ortf-mask-gen",
            4
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "fftin-reference-left",
            1
          ],
          "destination": [
            "ortf-mask-gen",
            5
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "fftin-reference-right",
            0
          ],
          "destination": [
            "ortf-mask-gen",
            6
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "fftin-reference-right",
            1
          ],
          "destination": [
            "ortf-mask-gen",
            7
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "fftin-mic-left",
            2
          ],
          "destination": [
            "ortf-mask-gen",
            8
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "ortf-mask-gen",
            0
          ],
          "destination": [
            "fftout-clean-left",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "ortf-mask-gen",
            1
          ],
          "destination": [
            "fftout-clean-left",
            1
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "ortf-mask-gen",
            2
          ],
          "destination": [
            "fftout-clean-right",
            0
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "ortf-mask-gen",
            3
          ],
          "destination": [
            "fftout-clean-right",
            1
          ]
        }
      },
      {
        "patchline": {
          "source": [
            "health-message-in",
            0
          ],
          "destination": [
            "ortf-mask-gen",
            0
          ]
        }
      }
    ]
  }
}
