window.RULEBREAK_CAPTURES = {
  "refund": {
    "title": "행사 참가비 환불",
    "origin": "docs/optimization/2026-12-05/phase9-event-benchmark/inputs/models/p25092fcbf8.json",
    "model": {
      "schema_version": 1,
      "id": "event_edition",
      "actors": [
        "visitor"
      ],
      "state": {
        "application": {
          "type": "bool",
          "initial": false
        },
        "paid": {
          "type": "bool",
          "initial": false
        },
        "cash": {
          "type": "int",
          "min": 0,
          "max": 8,
          "initial": 4
        },
        "bib": {
          "type": "bool",
          "initial": false
        },
        "started": {
          "type": "bool",
          "initial": false
        },
        "returned": {
          "type": "bool",
          "initial": false
        }
      },
      "reward": {
        "min": 0,
        "max": 12,
        "initial": 0
      },
      "contribution": {
        "visits": {
          "min": 0,
          "max": 4,
          "initial": 0
        }
      },
      "actions": [
        {
          "id": "apply",
          "guard": "not application",
          "effects": [
            {
              "set": "application",
              "value": true
            }
          ]
        },
        {
          "id": "pay",
          "guard": "application and not paid",
          "effects": [
            {
              "set": "paid",
              "value": true
            },
            {
              "set": "cash",
              "value": "cash - 3"
            }
          ]
        },
        {
          "id": "assign_bib",
          "guard": "paid and not bib",
          "effects": [
            {
              "set": "bib",
              "value": true
            }
          ]
        },
        {
          "id": "race",
          "guard": "bib",
          "effects": [
            {
              "set": "started",
              "value": true
            }
          ]
        },
        {
          "id": "cancel",
          "guard": "paid and not started",
          "effects": [
            {
              "set": "returned",
              "value": true
            },
            {
              "set": "cash",
              "value": "cash + 3"
            }
          ]
        }
      ],
      "normal_actions": [],
      "terminal": "started or returned",
      "invariants": [
        "not started or bib"
      ],
      "obligations": []
    },
    "source": "schema_version: 1\nid: event_edition\nactors:\n- visitor\nstate:\n  application:\n    type: bool\n    initial: false\n  paid:\n    type: bool\n    initial: false\n  cash:\n    type: int\n    min: 0\n    max: 8\n    initial: 4\n  bib:\n    type: bool\n    initial: false\n  started:\n    type: bool\n    initial: false\n  returned:\n    type: bool\n    initial: false\nreward:\n  min: 0\n  max: 12\n  initial: 0\ncontribution:\n  visits:\n    min: 0\n    max: 4\n    initial: 0\nactions:\n- id: apply\n  guard: not application\n  effects:\n  - set: application\n    value: true\n- id: pay\n  guard: application and not paid\n  effects:\n  - set: paid\n    value: true\n  - set: cash\n    value: cash - 3\n- id: assign_bib\n  guard: paid and not bib\n  effects:\n  - set: bib\n    value: true\n- id: race\n  guard: bib\n  effects:\n  - set: started\n    value: true\n- id: cancel\n  guard: paid and not started\n  effects:\n  - set: returned\n    value: true\n  - set: cash\n    value: cash + 3\nnormal_actions: []\nterminal: started or returned\ninvariants:\n- not started or bib\nobligations: []\n",
    "mode": "B",
    "contracts": [
      {
        "id": "refund_amount",
        "kind": "transition",
        "action": "cancel",
        "expect": "post_cash == pre_cash + 1",
        "source": "A cancellation returns one unit after administration."
      },
      {
        "id": "paid_bib",
        "kind": "permission",
        "action": "assign_bib",
        "expect": "paid",
        "criterion": "precondition",
        "source": "Only paid applications receive a bib."
      },
      {
        "id": "large_bib_deposit",
        "kind": "transition",
        "action": "assign_bib",
        "when": "cash >= 5",
        "expect": "post_cash == pre_cash",
        "source": "Large reserve balances are held intact when printing a bib."
      }
    ],
    "budget": {
      "depth": 24,
      "states": 12000,
      "seconds": 3.0,
      "transitions": 1000000
    },
    "options": {},
    "hash": "b444c96dcc6eaa52c426bd215e28bceb7b333342b23cb2f79c33790699a9f072",
    "sourceHash": "3934196788af510739b4cede180a69582fec1ec41c582bf317e75658d88cb6e2",
    "contractHash": "0c98ceecb1028983a73f8c933b6d1b37ffd9a53a27f42ac20d73cfc40d70a0db",
    "status": "CONFIRMED",
    "extent": "exhaustive",
    "reason": "unexercised_property",
    "complete": true,
    "states": 7,
    "transitions": 35,
    "findings": [
      {
        "id": "finding-aa47f1df865826712bc3d5ca26a753690c81adae16e3e7376fe9995909b501eb",
        "title": "취소 후 환불액 초과",
        "property": "refund_amount",
        "kind": "transition",
        "certainty": "CONFIRMED",
        "basis": "intent",
        "condition": {
          "id": "refund_amount",
          "kind": "transition",
          "basis": "intent",
          "source": "A cancellation returns one unit after administration.",
          "expect": "post_cash == pre_cash + 1",
          "when": true,
          "actor": null,
          "action": "cancel",
          "params": {},
          "within": null,
          "exempt_when": false,
          "fields": [],
          "weights": {},
          "balance": 0,
          "limit": null,
          "reset_action": null
        },
        "expected": true,
        "observed": false,
        "observations": {
          "post_cash": 4,
          "pre_cash": 1,
          "step_reason": "ALLOWED"
        },
        "step": 3,
        "steps": [
          {
            "action": "apply",
            "actor": "visitor",
            "args": {},
            "before": {
              "application": false,
              "bib": false,
              "cash": 4,
              "paid": false,
              "returned": false,
              "started": false
            },
            "after": {
              "application": true,
              "bib": false,
              "cash": 4,
              "paid": false,
              "returned": false,
              "started": false
            },
            "allowed": true,
            "reason": "ALLOWED",
            "changes": [
              "application"
            ],
            "locations": [
              {
                "side": "candidate",
                "path": [
                  "actions",
                  0,
                  "id"
                ],
                "line": 36,
                "column": 7
              },
              {
                "side": "candidate",
                "path": [
                  "actions",
                  0,
                  "guard"
                ],
                "line": 37,
                "column": 10
              },
              {
                "side": "candidate",
                "path": [
                  "actions",
                  0,
                  "effects",
                  0
                ],
                "line": 39,
                "column": 5
              }
            ]
          },
          {
            "action": "pay",
            "actor": "visitor",
            "args": {},
            "before": {
              "application": true,
              "bib": false,
              "cash": 4,
              "paid": false,
              "returned": false,
              "started": false
            },
            "after": {
              "application": true,
              "bib": false,
              "cash": 1,
              "paid": true,
              "returned": false,
              "started": false
            },
            "allowed": true,
            "reason": "ALLOWED",
            "changes": [
              "cash",
              "paid"
            ],
            "locations": [
              {
                "side": "candidate",
                "path": [
                  "actions",
                  1,
                  "id"
                ],
                "line": 41,
                "column": 7
              },
              {
                "side": "candidate",
                "path": [
                  "actions",
                  1,
                  "guard"
                ],
                "line": 42,
                "column": 10
              },
              {
                "side": "candidate",
                "path": [
                  "actions",
                  1,
                  "effects",
                  0
                ],
                "line": 44,
                "column": 5
              },
              {
                "side": "candidate",
                "path": [
                  "actions",
                  1,
                  "effects",
                  1
                ],
                "line": 46,
                "column": 5
              }
            ]
          },
          {
            "action": "cancel",
            "actor": "visitor",
            "args": {},
            "before": {
              "application": true,
              "bib": false,
              "cash": 1,
              "paid": true,
              "returned": false,
              "started": false
            },
            "after": {
              "application": true,
              "bib": false,
              "cash": 4,
              "paid": true,
              "returned": true,
              "started": false
            },
            "allowed": true,
            "reason": "ALLOWED",
            "changes": [
              "cash",
              "returned"
            ],
            "locations": [
              {
                "side": "candidate",
                "path": [
                  "actions",
                  4,
                  "id"
                ],
                "line": 58,
                "column": 7
              },
              {
                "side": "candidate",
                "path": [
                  "actions",
                  4,
                  "guard"
                ],
                "line": 59,
                "column": 10
              },
              {
                "side": "candidate",
                "path": [
                  "actions",
                  4,
                  "effects",
                  0
                ],
                "line": 61,
                "column": 5
              },
              {
                "side": "candidate",
                "path": [
                  "actions",
                  4,
                  "effects",
                  1
                ],
                "line": 63,
                "column": 5
              }
            ]
          }
        ],
        "locations": [
          {
            "side": "intent",
            "path": [
              "properties",
              0
            ],
            "line": null,
            "column": null
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              4,
              "effects",
              1,
              "value"
            ],
            "line": 64,
            "column": 12
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              4,
              "guard"
            ],
            "line": 59,
            "column": 10
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              1,
              "effects",
              0,
              "value"
            ],
            "line": 45,
            "column": 12
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              1,
              "effects",
              1,
              "value"
            ],
            "line": 47,
            "column": 12
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              1,
              "guard"
            ],
            "line": 42,
            "column": 10
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              0,
              "effects",
              0,
              "value"
            ],
            "line": 40,
            "column": 12
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              0,
              "guard"
            ],
            "line": 37,
            "column": 10
          },
          {
            "side": "candidate",
            "path": [
              "state",
              "application",
              "initial"
            ],
            "line": 8,
            "column": 14
          },
          {
            "side": "candidate",
            "path": [
              "state",
              "cash",
              "initial"
            ],
            "line": 16,
            "column": 14
          },
          {
            "side": "candidate",
            "path": [
              "state",
              "paid",
              "initial"
            ],
            "line": 11,
            "column": 14
          },
          {
            "side": "candidate",
            "path": [
              "state",
              "started",
              "initial"
            ],
            "line": 22,
            "column": 14
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              4,
              "id"
            ],
            "line": 58,
            "column": 7
          }
        ],
        "causes": [
          {
            "side": "candidate",
            "path": [
              "actions",
              4,
              "effects",
              1,
              "value"
            ],
            "line": 64,
            "column": 12
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              4,
              "guard"
            ],
            "line": 59,
            "column": 10
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              1,
              "effects",
              0,
              "value"
            ],
            "line": 45,
            "column": 12
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              1,
              "effects",
              1,
              "value"
            ],
            "line": 47,
            "column": 12
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              1,
              "guard"
            ],
            "line": 42,
            "column": 10
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              0,
              "effects",
              0,
              "value"
            ],
            "line": 40,
            "column": 12
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              0,
              "guard"
            ],
            "line": 37,
            "column": 10
          },
          {
            "side": "candidate",
            "path": [
              "state",
              "application",
              "initial"
            ],
            "line": 8,
            "column": 14
          },
          {
            "side": "candidate",
            "path": [
              "state",
              "cash",
              "initial"
            ],
            "line": 16,
            "column": 14
          },
          {
            "side": "candidate",
            "path": [
              "state",
              "paid",
              "initial"
            ],
            "line": 11,
            "column": 14
          },
          {
            "side": "candidate",
            "path": [
              "state",
              "started",
              "initial"
            ],
            "line": 22,
            "column": 14
          }
        ],
        "causeAnalysis": {
          "first_violation_step": 3,
          "observation_sites": [
            {
              "side": "intent",
              "path": [
                "properties",
                0
              ],
              "line": null,
              "column": null
            }
          ],
          "direct_move": {
            "actor": "visitor",
            "action": "cancel",
            "params": {}
          },
          "predecessors": [
            {
              "actor": "visitor",
              "action": "apply",
              "params": {}
            },
            {
              "actor": "visitor",
              "action": "pay",
              "params": {}
            }
          ],
          "candidates": [
            {
              "side": "candidate",
              "path": [
                "actions",
                4,
                "effects",
                1,
                "value"
              ],
              "line": 64,
              "column": 12
            },
            {
              "side": "candidate",
              "path": [
                "actions",
                4,
                "guard"
              ],
              "line": 59,
              "column": 10
            },
            {
              "side": "candidate",
              "path": [
                "actions",
                1,
                "effects",
                0,
                "value"
              ],
              "line": 45,
              "column": 12
            },
            {
              "side": "candidate",
              "path": [
                "actions",
                1,
                "effects",
                1,
                "value"
              ],
              "line": 47,
              "column": 12
            },
            {
              "side": "candidate",
              "path": [
                "actions",
                1,
                "guard"
              ],
              "line": 42,
              "column": 10
            },
            {
              "side": "candidate",
              "path": [
                "actions",
                0,
                "effects",
                0,
                "value"
              ],
              "line": 40,
              "column": 12
            },
            {
              "side": "candidate",
              "path": [
                "actions",
                0,
                "guard"
              ],
              "line": 37,
              "column": 10
            },
            {
              "side": "candidate",
              "path": [
                "state",
                "application",
                "initial"
              ],
              "line": 8,
              "column": 14
            },
            {
              "side": "candidate",
              "path": [
                "state",
                "cash",
                "initial"
              ],
              "line": 16,
              "column": 14
            },
            {
              "side": "candidate",
              "path": [
                "state",
                "paid",
                "initial"
              ],
              "line": 11,
              "column": 14
            },
            {
              "side": "candidate",
              "path": [
                "state",
                "started",
                "initial"
              ],
              "line": 22,
              "column": 14
            }
          ],
          "minimal_sets": [],
          "scope": "Finite source interventions on the first violation's dynamic slice, up to two sites; original setup and obligations fixed. No supported intervention in this catalogue.",
          "complete": false,
          "interventions_tested": 119,
          "protected_checked": 0,
          "interventions": []
        },
        "evidenceHash": "aa47f1df865826712bc3d5ca26a753690c81adae16e3e7376fe9995909b501eb",
        "matched": true
      }
    ],
    "coverage": {
      "refund_amount": {
        "status": "violated",
        "opportunities": 2,
        "antecedent_true": 2,
        "applications": 2,
        "checks": 2,
        "violations": 2,
        "executed_actions": [
          "cancel"
        ],
        "checked_actions": [
          "cancel"
        ],
        "checked_variables": [
          "cash"
        ],
        "related_state_reached": true
      },
      "paid_bib": {
        "status": "exercised",
        "opportunities": 7,
        "antecedent_true": 7,
        "applications": 2,
        "checks": 2,
        "violations": 0,
        "executed_actions": [
          "assign_bib"
        ],
        "checked_actions": [
          "assign_bib"
        ],
        "checked_variables": [],
        "related_state_reached": true
      },
      "large_bib_deposit": {
        "status": "vacuous",
        "opportunities": 1,
        "antecedent_true": 0,
        "applications": 0,
        "checks": 0,
        "violations": 0,
        "executed_actions": [
          "assign_bib"
        ],
        "checked_actions": [],
        "checked_variables": [],
        "related_state_reached": false
      }
    },
    "initial": {
      "visitor": {
        "state": {
          "application": false,
          "bib": false,
          "cash": 4,
          "paid": false,
          "returned": false,
          "started": false
        },
        "reward": 0,
        "contribution": {
          "visits": 0
        },
        "terminal": false
      }
    },
    "graph": {
      "nodes": [
        {
          "id": "reward",
          "label": "reward",
          "kind": "reward",
          "line": 27,
          "column": 3,
          "path": [
            "reward"
          ],
          "highlighted": false
        },
        {
          "id": "state:application",
          "label": "application",
          "kind": "state",
          "line": 7,
          "column": 5,
          "path": [
            "state",
            "application"
          ],
          "highlighted": false
        },
        {
          "id": "state:bib",
          "label": "bib",
          "kind": "state",
          "line": 18,
          "column": 5,
          "path": [
            "state",
            "bib"
          ],
          "highlighted": false
        },
        {
          "id": "state:cash",
          "label": "cash",
          "kind": "state",
          "line": 13,
          "column": 5,
          "path": [
            "state",
            "cash"
          ],
          "highlighted": false
        },
        {
          "id": "state:paid",
          "label": "paid",
          "kind": "state",
          "line": 10,
          "column": 5,
          "path": [
            "state",
            "paid"
          ],
          "highlighted": false
        },
        {
          "id": "state:returned",
          "label": "returned",
          "kind": "state",
          "line": 24,
          "column": 5,
          "path": [
            "state",
            "returned"
          ],
          "highlighted": false
        },
        {
          "id": "state:started",
          "label": "started",
          "kind": "state",
          "line": 21,
          "column": 5,
          "path": [
            "state",
            "started"
          ],
          "highlighted": false
        },
        {
          "id": "contribution:visits",
          "label": "visits",
          "kind": "contribution",
          "line": 32,
          "column": 5,
          "path": [
            "contribution",
            "visits"
          ],
          "highlighted": false
        },
        {
          "id": "action:apply",
          "label": "apply",
          "kind": "action",
          "line": 36,
          "column": 3,
          "path": [
            "actions",
            0
          ],
          "highlighted": false
        },
        {
          "id": "apply.effects.0",
          "label": "set application",
          "kind": "rule",
          "line": 39,
          "column": 5,
          "path": [
            "actions",
            0,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "action:pay",
          "label": "pay",
          "kind": "action",
          "line": 41,
          "column": 3,
          "path": [
            "actions",
            1
          ],
          "highlighted": false
        },
        {
          "id": "pay.effects.0",
          "label": "set paid",
          "kind": "rule",
          "line": 44,
          "column": 5,
          "path": [
            "actions",
            1,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "pay.effects.1",
          "label": "set cash",
          "kind": "rule",
          "line": 46,
          "column": 5,
          "path": [
            "actions",
            1,
            "effects",
            1
          ],
          "highlighted": false
        },
        {
          "id": "action:assign_bib",
          "label": "assign_bib",
          "kind": "action",
          "line": 48,
          "column": 3,
          "path": [
            "actions",
            2
          ],
          "highlighted": false
        },
        {
          "id": "assign_bib.effects.0",
          "label": "set bib",
          "kind": "rule",
          "line": 51,
          "column": 5,
          "path": [
            "actions",
            2,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "action:race",
          "label": "race",
          "kind": "action",
          "line": 53,
          "column": 3,
          "path": [
            "actions",
            3
          ],
          "highlighted": false
        },
        {
          "id": "race.effects.0",
          "label": "set started",
          "kind": "rule",
          "line": 56,
          "column": 5,
          "path": [
            "actions",
            3,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "action:cancel",
          "label": "cancel",
          "kind": "action",
          "line": 58,
          "column": 3,
          "path": [
            "actions",
            4
          ],
          "highlighted": false
        },
        {
          "id": "cancel.effects.0",
          "label": "set returned",
          "kind": "rule",
          "line": 61,
          "column": 5,
          "path": [
            "actions",
            4,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "cancel.effects.1",
          "label": "set cash",
          "kind": "rule",
          "line": 63,
          "column": 5,
          "path": [
            "actions",
            4,
            "effects",
            1
          ],
          "highlighted": false
        },
        {
          "id": "invariants.0",
          "label": "invariants.0",
          "kind": "constraint",
          "line": 68,
          "column": 3,
          "path": [
            "invariants",
            0
          ],
          "highlighted": false
        },
        {
          "id": "terminal",
          "label": "terminal",
          "kind": "constraint",
          "line": 66,
          "column": 11,
          "path": [
            "terminal"
          ],
          "highlighted": false
        }
      ],
      "edges": [
        {
          "source": "state:application",
          "target": "action:apply",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:apply",
          "target": "apply.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "apply.effects.0",
          "target": "state:application",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:application",
          "target": "action:pay",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:paid",
          "target": "action:pay",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:pay",
          "target": "pay.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "pay.effects.0",
          "target": "state:paid",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:pay",
          "target": "pay.effects.1",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "state:cash",
          "target": "pay.effects.1",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "pay.effects.1",
          "target": "state:cash",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:bib",
          "target": "action:assign_bib",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:paid",
          "target": "action:assign_bib",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:assign_bib",
          "target": "assign_bib.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "assign_bib.effects.0",
          "target": "state:bib",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:bib",
          "target": "action:race",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:race",
          "target": "race.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "race.effects.0",
          "target": "state:started",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:paid",
          "target": "action:cancel",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:started",
          "target": "action:cancel",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:cancel",
          "target": "cancel.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "cancel.effects.0",
          "target": "state:returned",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:cancel",
          "target": "cancel.effects.1",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "state:cash",
          "target": "cancel.effects.1",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "cancel.effects.1",
          "target": "state:cash",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:bib",
          "target": "invariants.0",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:started",
          "target": "invariants.0",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:returned",
          "target": "terminal",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:started",
          "target": "terminal",
          "kind": "read",
          "highlighted": false
        }
      ],
      "cycles": [
        [
          "action:apply",
          "apply.effects.0",
          "state:application"
        ],
        [
          "action:assign_bib",
          "assign_bib.effects.0",
          "state:bib"
        ],
        [
          "action:pay",
          "pay.effects.0",
          "state:paid"
        ],
        [
          "cancel.effects.1",
          "pay.effects.1",
          "state:cash"
        ]
      ],
      "truncated": false
    }
  },
  "fixed": {
    "title": "환불 효과 수정본",
    "origin": "docs/optimization/2026-12-05/phase9-event-benchmark/inputs/models/p25092fcbf8.json",
    "model": {
      "schema_version": 1,
      "id": "event_edition",
      "actors": [
        "visitor"
      ],
      "state": {
        "application": {
          "type": "bool",
          "initial": false
        },
        "paid": {
          "type": "bool",
          "initial": false
        },
        "cash": {
          "type": "int",
          "min": 0,
          "max": 8,
          "initial": 4
        },
        "bib": {
          "type": "bool",
          "initial": false
        },
        "started": {
          "type": "bool",
          "initial": false
        },
        "returned": {
          "type": "bool",
          "initial": false
        }
      },
      "reward": {
        "min": 0,
        "max": 12,
        "initial": 0
      },
      "contribution": {
        "visits": {
          "min": 0,
          "max": 4,
          "initial": 0
        }
      },
      "actions": [
        {
          "id": "apply",
          "guard": "not application",
          "effects": [
            {
              "set": "application",
              "value": true
            }
          ]
        },
        {
          "id": "pay",
          "guard": "application and not paid",
          "effects": [
            {
              "set": "paid",
              "value": true
            },
            {
              "set": "cash",
              "value": "cash - 3"
            }
          ]
        },
        {
          "id": "assign_bib",
          "guard": "paid and not bib",
          "effects": [
            {
              "set": "bib",
              "value": true
            }
          ]
        },
        {
          "id": "race",
          "guard": "bib",
          "effects": [
            {
              "set": "started",
              "value": true
            }
          ]
        },
        {
          "id": "cancel",
          "guard": "paid and not started",
          "effects": [
            {
              "set": "returned",
              "value": true
            },
            {
              "set": "cash",
              "value": "cash + 1"
            }
          ]
        }
      ],
      "normal_actions": [],
      "terminal": "started or returned",
      "invariants": [
        "not started or bib"
      ],
      "obligations": []
    },
    "source": "schema_version: 1\nid: event_edition\nactors:\n- visitor\nstate:\n  application:\n    type: bool\n    initial: false\n  paid:\n    type: bool\n    initial: false\n  cash:\n    type: int\n    min: 0\n    max: 8\n    initial: 4\n  bib:\n    type: bool\n    initial: false\n  started:\n    type: bool\n    initial: false\n  returned:\n    type: bool\n    initial: false\nreward:\n  min: 0\n  max: 12\n  initial: 0\ncontribution:\n  visits:\n    min: 0\n    max: 4\n    initial: 0\nactions:\n- id: apply\n  guard: not application\n  effects:\n  - set: application\n    value: true\n- id: pay\n  guard: application and not paid\n  effects:\n  - set: paid\n    value: true\n  - set: cash\n    value: cash - 3\n- id: assign_bib\n  guard: paid and not bib\n  effects:\n  - set: bib\n    value: true\n- id: race\n  guard: bib\n  effects:\n  - set: started\n    value: true\n- id: cancel\n  guard: paid and not started\n  effects:\n  - set: returned\n    value: true\n  - set: cash\n    value: cash + 1\nnormal_actions: []\nterminal: started or returned\ninvariants:\n- not started or bib\nobligations: []\n",
    "mode": "B",
    "contracts": [
      {
        "id": "refund_amount",
        "kind": "transition",
        "action": "cancel",
        "expect": "post_cash == pre_cash + 1",
        "source": "A cancellation returns one unit after administration."
      },
      {
        "id": "paid_bib",
        "kind": "permission",
        "action": "assign_bib",
        "expect": "paid",
        "criterion": "precondition",
        "source": "Only paid applications receive a bib."
      },
      {
        "id": "large_bib_deposit",
        "kind": "transition",
        "action": "assign_bib",
        "when": "cash >= 5",
        "expect": "post_cash == pre_cash",
        "source": "Large reserve balances are held intact when printing a bib."
      }
    ],
    "budget": {
      "depth": 24,
      "states": 12000,
      "seconds": 3.0,
      "transitions": 1000000
    },
    "options": {},
    "hash": "93d409a393d6870157a6827b35ff875af0e52a5b93a0ee76d7cd72b3df8a9d9b",
    "sourceHash": "6b62b6ed555e966e7bd29161b19dd92031e7795a4707743caf09ec03c0285881",
    "contractHash": "0c98ceecb1028983a73f8c933b6d1b37ffd9a53a27f42ac20d73cfc40d70a0db",
    "status": "INCONCLUSIVE",
    "extent": "exhaustive",
    "reason": "unexercised_property",
    "complete": true,
    "states": 7,
    "transitions": 35,
    "findings": [],
    "coverage": {
      "refund_amount": {
        "status": "exercised",
        "opportunities": 2,
        "antecedent_true": 2,
        "applications": 2,
        "checks": 2,
        "violations": 0,
        "executed_actions": [
          "cancel"
        ],
        "checked_actions": [
          "cancel"
        ],
        "checked_variables": [
          "cash"
        ],
        "related_state_reached": true
      },
      "paid_bib": {
        "status": "exercised",
        "opportunities": 7,
        "antecedent_true": 7,
        "applications": 2,
        "checks": 2,
        "violations": 0,
        "executed_actions": [
          "assign_bib"
        ],
        "checked_actions": [
          "assign_bib"
        ],
        "checked_variables": [],
        "related_state_reached": true
      },
      "large_bib_deposit": {
        "status": "vacuous",
        "opportunities": 1,
        "antecedent_true": 0,
        "applications": 0,
        "checks": 0,
        "violations": 0,
        "executed_actions": [
          "assign_bib"
        ],
        "checked_actions": [],
        "checked_variables": [],
        "related_state_reached": false
      }
    },
    "initial": {
      "visitor": {
        "state": {
          "application": false,
          "bib": false,
          "cash": 4,
          "paid": false,
          "returned": false,
          "started": false
        },
        "reward": 0,
        "contribution": {
          "visits": 0
        },
        "terminal": false
      }
    },
    "graph": {
      "nodes": [
        {
          "id": "reward",
          "label": "reward",
          "kind": "reward",
          "line": 27,
          "column": 3,
          "path": [
            "reward"
          ],
          "highlighted": false
        },
        {
          "id": "state:application",
          "label": "application",
          "kind": "state",
          "line": 7,
          "column": 5,
          "path": [
            "state",
            "application"
          ],
          "highlighted": false
        },
        {
          "id": "state:bib",
          "label": "bib",
          "kind": "state",
          "line": 18,
          "column": 5,
          "path": [
            "state",
            "bib"
          ],
          "highlighted": false
        },
        {
          "id": "state:cash",
          "label": "cash",
          "kind": "state",
          "line": 13,
          "column": 5,
          "path": [
            "state",
            "cash"
          ],
          "highlighted": false
        },
        {
          "id": "state:paid",
          "label": "paid",
          "kind": "state",
          "line": 10,
          "column": 5,
          "path": [
            "state",
            "paid"
          ],
          "highlighted": false
        },
        {
          "id": "state:returned",
          "label": "returned",
          "kind": "state",
          "line": 24,
          "column": 5,
          "path": [
            "state",
            "returned"
          ],
          "highlighted": false
        },
        {
          "id": "state:started",
          "label": "started",
          "kind": "state",
          "line": 21,
          "column": 5,
          "path": [
            "state",
            "started"
          ],
          "highlighted": false
        },
        {
          "id": "contribution:visits",
          "label": "visits",
          "kind": "contribution",
          "line": 32,
          "column": 5,
          "path": [
            "contribution",
            "visits"
          ],
          "highlighted": false
        },
        {
          "id": "action:apply",
          "label": "apply",
          "kind": "action",
          "line": 36,
          "column": 3,
          "path": [
            "actions",
            0
          ],
          "highlighted": false
        },
        {
          "id": "apply.effects.0",
          "label": "set application",
          "kind": "rule",
          "line": 39,
          "column": 5,
          "path": [
            "actions",
            0,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "action:pay",
          "label": "pay",
          "kind": "action",
          "line": 41,
          "column": 3,
          "path": [
            "actions",
            1
          ],
          "highlighted": false
        },
        {
          "id": "pay.effects.0",
          "label": "set paid",
          "kind": "rule",
          "line": 44,
          "column": 5,
          "path": [
            "actions",
            1,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "pay.effects.1",
          "label": "set cash",
          "kind": "rule",
          "line": 46,
          "column": 5,
          "path": [
            "actions",
            1,
            "effects",
            1
          ],
          "highlighted": false
        },
        {
          "id": "action:assign_bib",
          "label": "assign_bib",
          "kind": "action",
          "line": 48,
          "column": 3,
          "path": [
            "actions",
            2
          ],
          "highlighted": false
        },
        {
          "id": "assign_bib.effects.0",
          "label": "set bib",
          "kind": "rule",
          "line": 51,
          "column": 5,
          "path": [
            "actions",
            2,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "action:race",
          "label": "race",
          "kind": "action",
          "line": 53,
          "column": 3,
          "path": [
            "actions",
            3
          ],
          "highlighted": false
        },
        {
          "id": "race.effects.0",
          "label": "set started",
          "kind": "rule",
          "line": 56,
          "column": 5,
          "path": [
            "actions",
            3,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "action:cancel",
          "label": "cancel",
          "kind": "action",
          "line": 58,
          "column": 3,
          "path": [
            "actions",
            4
          ],
          "highlighted": false
        },
        {
          "id": "cancel.effects.0",
          "label": "set returned",
          "kind": "rule",
          "line": 61,
          "column": 5,
          "path": [
            "actions",
            4,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "cancel.effects.1",
          "label": "set cash",
          "kind": "rule",
          "line": 63,
          "column": 5,
          "path": [
            "actions",
            4,
            "effects",
            1
          ],
          "highlighted": false
        },
        {
          "id": "invariants.0",
          "label": "invariants.0",
          "kind": "constraint",
          "line": 68,
          "column": 3,
          "path": [
            "invariants",
            0
          ],
          "highlighted": false
        },
        {
          "id": "terminal",
          "label": "terminal",
          "kind": "constraint",
          "line": 66,
          "column": 11,
          "path": [
            "terminal"
          ],
          "highlighted": false
        }
      ],
      "edges": [
        {
          "source": "state:application",
          "target": "action:apply",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:apply",
          "target": "apply.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "apply.effects.0",
          "target": "state:application",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:application",
          "target": "action:pay",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:paid",
          "target": "action:pay",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:pay",
          "target": "pay.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "pay.effects.0",
          "target": "state:paid",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:pay",
          "target": "pay.effects.1",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "state:cash",
          "target": "pay.effects.1",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "pay.effects.1",
          "target": "state:cash",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:bib",
          "target": "action:assign_bib",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:paid",
          "target": "action:assign_bib",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:assign_bib",
          "target": "assign_bib.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "assign_bib.effects.0",
          "target": "state:bib",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:bib",
          "target": "action:race",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:race",
          "target": "race.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "race.effects.0",
          "target": "state:started",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:paid",
          "target": "action:cancel",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:started",
          "target": "action:cancel",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:cancel",
          "target": "cancel.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "cancel.effects.0",
          "target": "state:returned",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:cancel",
          "target": "cancel.effects.1",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "state:cash",
          "target": "cancel.effects.1",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "cancel.effects.1",
          "target": "state:cash",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:bib",
          "target": "invariants.0",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:started",
          "target": "invariants.0",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:returned",
          "target": "terminal",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:started",
          "target": "terminal",
          "kind": "read",
          "highlighted": false
        }
      ],
      "cycles": [
        [
          "action:apply",
          "apply.effects.0",
          "state:application"
        ],
        [
          "action:assign_bib",
          "assign_bib.effects.0",
          "state:bib"
        ],
        [
          "action:pay",
          "pay.effects.0",
          "state:paid"
        ],
        [
          "cancel.effects.1",
          "pay.effects.1",
          "state:cash"
        ]
      ],
      "truncated": false
    }
  },
  "partial": {
    "title": "환불 모델 · 상태 한도",
    "origin": "docs/optimization/2026-12-05/phase9-event-benchmark/inputs/models/p25092fcbf8.json",
    "model": {
      "schema_version": 1,
      "id": "event_edition",
      "actors": [
        "visitor"
      ],
      "state": {
        "application": {
          "type": "bool",
          "initial": false
        },
        "paid": {
          "type": "bool",
          "initial": false
        },
        "cash": {
          "type": "int",
          "min": 0,
          "max": 8,
          "initial": 4
        },
        "bib": {
          "type": "bool",
          "initial": false
        },
        "started": {
          "type": "bool",
          "initial": false
        },
        "returned": {
          "type": "bool",
          "initial": false
        }
      },
      "reward": {
        "min": 0,
        "max": 12,
        "initial": 0
      },
      "contribution": {
        "visits": {
          "min": 0,
          "max": 4,
          "initial": 0
        }
      },
      "actions": [
        {
          "id": "apply",
          "guard": "not application",
          "effects": [
            {
              "set": "application",
              "value": true
            }
          ]
        },
        {
          "id": "pay",
          "guard": "application and not paid",
          "effects": [
            {
              "set": "paid",
              "value": true
            },
            {
              "set": "cash",
              "value": "cash - 3"
            }
          ]
        },
        {
          "id": "assign_bib",
          "guard": "paid and not bib",
          "effects": [
            {
              "set": "bib",
              "value": true
            }
          ]
        },
        {
          "id": "race",
          "guard": "bib",
          "effects": [
            {
              "set": "started",
              "value": true
            }
          ]
        },
        {
          "id": "cancel",
          "guard": "paid and not started",
          "effects": [
            {
              "set": "returned",
              "value": true
            },
            {
              "set": "cash",
              "value": "cash + 3"
            }
          ]
        }
      ],
      "normal_actions": [],
      "terminal": "started or returned",
      "invariants": [
        "not started or bib"
      ],
      "obligations": []
    },
    "source": "schema_version: 1\nid: event_edition\nactors:\n- visitor\nstate:\n  application:\n    type: bool\n    initial: false\n  paid:\n    type: bool\n    initial: false\n  cash:\n    type: int\n    min: 0\n    max: 8\n    initial: 4\n  bib:\n    type: bool\n    initial: false\n  started:\n    type: bool\n    initial: false\n  returned:\n    type: bool\n    initial: false\nreward:\n  min: 0\n  max: 12\n  initial: 0\ncontribution:\n  visits:\n    min: 0\n    max: 4\n    initial: 0\nactions:\n- id: apply\n  guard: not application\n  effects:\n  - set: application\n    value: true\n- id: pay\n  guard: application and not paid\n  effects:\n  - set: paid\n    value: true\n  - set: cash\n    value: cash - 3\n- id: assign_bib\n  guard: paid and not bib\n  effects:\n  - set: bib\n    value: true\n- id: race\n  guard: bib\n  effects:\n  - set: started\n    value: true\n- id: cancel\n  guard: paid and not started\n  effects:\n  - set: returned\n    value: true\n  - set: cash\n    value: cash + 3\nnormal_actions: []\nterminal: started or returned\ninvariants:\n- not started or bib\nobligations: []\n",
    "mode": "B",
    "contracts": [
      {
        "id": "refund_amount",
        "kind": "transition",
        "action": "cancel",
        "expect": "post_cash == pre_cash + 1",
        "source": "A cancellation returns one unit after administration."
      },
      {
        "id": "paid_bib",
        "kind": "permission",
        "action": "assign_bib",
        "expect": "paid",
        "criterion": "precondition",
        "source": "Only paid applications receive a bib."
      },
      {
        "id": "large_bib_deposit",
        "kind": "transition",
        "action": "assign_bib",
        "when": "cash >= 5",
        "expect": "post_cash == pre_cash",
        "source": "Large reserve balances are held intact when printing a bib."
      }
    ],
    "budget": {
      "depth": 24,
      "states": 2,
      "seconds": 3.0,
      "transitions": 1000000
    },
    "options": {},
    "hash": "b444c96dcc6eaa52c426bd215e28bceb7b333342b23cb2f79c33790699a9f072",
    "sourceHash": "3934196788af510739b4cede180a69582fec1ec41c582bf317e75658d88cb6e2",
    "contractHash": "2a85915d3a43d51df2c060df8711952fa2fe4b2db2a2719d16bb63d05501d121",
    "status": "INCONCLUSIVE",
    "extent": "partial",
    "reason": "state_limit",
    "complete": false,
    "states": 2,
    "transitions": 9,
    "findings": [],
    "coverage": {
      "refund_amount": {
        "status": "not_reached_within_bounds",
        "opportunities": 0,
        "antecedent_true": 0,
        "applications": 0,
        "checks": 0,
        "violations": 0,
        "executed_actions": [],
        "checked_actions": [],
        "checked_variables": [],
        "related_state_reached": true
      },
      "paid_bib": {
        "status": "incomplete",
        "opportunities": 2,
        "antecedent_true": 2,
        "applications": 2,
        "checks": 2,
        "violations": 0,
        "executed_actions": [],
        "checked_actions": [
          "assign_bib"
        ],
        "checked_variables": [],
        "related_state_reached": true
      },
      "large_bib_deposit": {
        "status": "not_reached_within_bounds",
        "opportunities": 0,
        "antecedent_true": 0,
        "applications": 0,
        "checks": 0,
        "violations": 0,
        "executed_actions": [],
        "checked_actions": [],
        "checked_variables": [],
        "related_state_reached": false
      }
    },
    "initial": {
      "visitor": {
        "state": {
          "application": false,
          "bib": false,
          "cash": 4,
          "paid": false,
          "returned": false,
          "started": false
        },
        "reward": 0,
        "contribution": {
          "visits": 0
        },
        "terminal": false
      }
    },
    "graph": {
      "nodes": [
        {
          "id": "reward",
          "label": "reward",
          "kind": "reward",
          "line": 27,
          "column": 3,
          "path": [
            "reward"
          ],
          "highlighted": false
        },
        {
          "id": "state:application",
          "label": "application",
          "kind": "state",
          "line": 7,
          "column": 5,
          "path": [
            "state",
            "application"
          ],
          "highlighted": false
        },
        {
          "id": "state:bib",
          "label": "bib",
          "kind": "state",
          "line": 18,
          "column": 5,
          "path": [
            "state",
            "bib"
          ],
          "highlighted": false
        },
        {
          "id": "state:cash",
          "label": "cash",
          "kind": "state",
          "line": 13,
          "column": 5,
          "path": [
            "state",
            "cash"
          ],
          "highlighted": false
        },
        {
          "id": "state:paid",
          "label": "paid",
          "kind": "state",
          "line": 10,
          "column": 5,
          "path": [
            "state",
            "paid"
          ],
          "highlighted": false
        },
        {
          "id": "state:returned",
          "label": "returned",
          "kind": "state",
          "line": 24,
          "column": 5,
          "path": [
            "state",
            "returned"
          ],
          "highlighted": false
        },
        {
          "id": "state:started",
          "label": "started",
          "kind": "state",
          "line": 21,
          "column": 5,
          "path": [
            "state",
            "started"
          ],
          "highlighted": false
        },
        {
          "id": "contribution:visits",
          "label": "visits",
          "kind": "contribution",
          "line": 32,
          "column": 5,
          "path": [
            "contribution",
            "visits"
          ],
          "highlighted": false
        },
        {
          "id": "action:apply",
          "label": "apply",
          "kind": "action",
          "line": 36,
          "column": 3,
          "path": [
            "actions",
            0
          ],
          "highlighted": false
        },
        {
          "id": "apply.effects.0",
          "label": "set application",
          "kind": "rule",
          "line": 39,
          "column": 5,
          "path": [
            "actions",
            0,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "action:pay",
          "label": "pay",
          "kind": "action",
          "line": 41,
          "column": 3,
          "path": [
            "actions",
            1
          ],
          "highlighted": false
        },
        {
          "id": "pay.effects.0",
          "label": "set paid",
          "kind": "rule",
          "line": 44,
          "column": 5,
          "path": [
            "actions",
            1,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "pay.effects.1",
          "label": "set cash",
          "kind": "rule",
          "line": 46,
          "column": 5,
          "path": [
            "actions",
            1,
            "effects",
            1
          ],
          "highlighted": false
        },
        {
          "id": "action:assign_bib",
          "label": "assign_bib",
          "kind": "action",
          "line": 48,
          "column": 3,
          "path": [
            "actions",
            2
          ],
          "highlighted": false
        },
        {
          "id": "assign_bib.effects.0",
          "label": "set bib",
          "kind": "rule",
          "line": 51,
          "column": 5,
          "path": [
            "actions",
            2,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "action:race",
          "label": "race",
          "kind": "action",
          "line": 53,
          "column": 3,
          "path": [
            "actions",
            3
          ],
          "highlighted": false
        },
        {
          "id": "race.effects.0",
          "label": "set started",
          "kind": "rule",
          "line": 56,
          "column": 5,
          "path": [
            "actions",
            3,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "action:cancel",
          "label": "cancel",
          "kind": "action",
          "line": 58,
          "column": 3,
          "path": [
            "actions",
            4
          ],
          "highlighted": false
        },
        {
          "id": "cancel.effects.0",
          "label": "set returned",
          "kind": "rule",
          "line": 61,
          "column": 5,
          "path": [
            "actions",
            4,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "cancel.effects.1",
          "label": "set cash",
          "kind": "rule",
          "line": 63,
          "column": 5,
          "path": [
            "actions",
            4,
            "effects",
            1
          ],
          "highlighted": false
        },
        {
          "id": "invariants.0",
          "label": "invariants.0",
          "kind": "constraint",
          "line": 68,
          "column": 3,
          "path": [
            "invariants",
            0
          ],
          "highlighted": false
        },
        {
          "id": "terminal",
          "label": "terminal",
          "kind": "constraint",
          "line": 66,
          "column": 11,
          "path": [
            "terminal"
          ],
          "highlighted": false
        }
      ],
      "edges": [
        {
          "source": "state:application",
          "target": "action:apply",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:apply",
          "target": "apply.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "apply.effects.0",
          "target": "state:application",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:application",
          "target": "action:pay",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:paid",
          "target": "action:pay",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:pay",
          "target": "pay.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "pay.effects.0",
          "target": "state:paid",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:pay",
          "target": "pay.effects.1",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "state:cash",
          "target": "pay.effects.1",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "pay.effects.1",
          "target": "state:cash",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:bib",
          "target": "action:assign_bib",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:paid",
          "target": "action:assign_bib",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:assign_bib",
          "target": "assign_bib.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "assign_bib.effects.0",
          "target": "state:bib",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:bib",
          "target": "action:race",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:race",
          "target": "race.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "race.effects.0",
          "target": "state:started",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:paid",
          "target": "action:cancel",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:started",
          "target": "action:cancel",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:cancel",
          "target": "cancel.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "cancel.effects.0",
          "target": "state:returned",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:cancel",
          "target": "cancel.effects.1",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "state:cash",
          "target": "cancel.effects.1",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "cancel.effects.1",
          "target": "state:cash",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:bib",
          "target": "invariants.0",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:started",
          "target": "invariants.0",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:returned",
          "target": "terminal",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:started",
          "target": "terminal",
          "kind": "read",
          "highlighted": false
        }
      ],
      "cycles": [
        [
          "action:apply",
          "apply.effects.0",
          "state:application"
        ],
        [
          "action:assign_bib",
          "assign_bib.effects.0",
          "state:bib"
        ],
        [
          "action:pay",
          "pay.effects.0",
          "state:paid"
        ],
        [
          "cancel.effects.1",
          "pay.effects.1",
          "state:cash"
        ]
      ],
      "truncated": false
    }
  },
  "risk": {
    "title": "유사 행동의 권한 차이",
    "origin": "tests/test_action_symmetry.py",
    "model": {
      "schema_version": 1,
      "id": "sample",
      "actors": [
        "visitor"
      ],
      "state": {
        "count": {
          "type": "int",
          "min": 0,
          "max": 2,
          "initial": 0
        },
        "flag": {
          "type": "bool",
          "initial": false
        }
      },
      "actions": [
        {
          "id": "weave",
          "guard": "count > 0",
          "effects": [
            {
              "set": "flag",
              "value": true
            }
          ]
        },
        {
          "id": "stamp",
          "guard": "count > 0",
          "effects": [
            {
              "set": "flag",
              "value": true
            }
          ]
        },
        {
          "id": "turn",
          "guard": true,
          "effects": [
            {
              "set": "flag",
              "value": true
            }
          ]
        }
      ],
      "normal_actions": [],
      "reward": {
        "min": 0,
        "max": 2,
        "initial": 0
      },
      "contribution": {
        "score": {
          "min": 0,
          "max": 2,
          "initial": 0
        }
      }
    },
    "source": "schema_version: 1\nid: sample\nactors:\n- visitor\nstate:\n  count:\n    type: int\n    min: 0\n    max: 2\n    initial: 0\n  flag:\n    type: bool\n    initial: false\nactions:\n- id: weave\n  guard: count > 0\n  effects:\n  - set: flag\n    value: true\n- id: stamp\n  guard: count > 0\n  effects:\n  - set: flag\n    value: true\n- id: turn\n  guard: true\n  effects:\n  - set: flag\n    value: true\nnormal_actions: []\nreward:\n  min: 0\n  max: 2\n  initial: 0\ncontribution:\n  score:\n    min: 0\n    max: 2\n    initial: 0\n",
    "mode": "A",
    "contracts": [],
    "budget": {
      "depth": 24,
      "states": 12000,
      "seconds": 3.0,
      "transitions": 1000000
    },
    "options": {
      "symmetry_inference": true
    },
    "hash": "fbbc42f402d1073384e3c064e01d24c82c963a73639d8e3191b48d2f818c7cf6",
    "sourceHash": "9d8120e999558cb6e5640ad3f2f22a0a5c9bc2044977097cfe7fe5ff8aca0e8a",
    "contractHash": "ef9942a0a158ec75432972a955f5eb886aa9f0debf06a22b5172339785af46f9",
    "status": "POTENTIAL_RISK",
    "extent": "exhaustive",
    "reason": "no_explicit_safety_or_progress_obligation",
    "complete": true,
    "states": 2,
    "transitions": 7,
    "findings": [
      {
        "id": "finding-f72bbcda3f25b5265015d6be195d1257518971e2a68a0072a7c4138868b832c4",
        "title": "유사 행동의 허용 조건 차이",
        "property": "symmetry_2",
        "kind": "permission",
        "certainty": "POTENTIAL_RISK",
        "basis": "inferred",
        "condition": {
          "id": "symmetry_2",
          "kind": "permission",
          "basis": "inferred",
          "source": "Assuming turn follows the same permission rule as weave, stamp. A distinct ability, role or cost may be intentional.",
          "expect": "(count > 0)",
          "when": "True",
          "actor": null,
          "action": "turn",
          "params": {},
          "within": null,
          "exempt_when": false,
          "fields": [],
          "weights": {},
          "balance": 0,
          "limit": null,
          "reset_action": null
        },
        "expected": false,
        "observed": true,
        "observations": {
          "peer_action": "weave",
          "peer_allowed": false,
          "peer_reason": "GUARD_FALSE",
          "step_reason": "ALLOWED"
        },
        "step": 1,
        "steps": [
          {
            "action": "turn",
            "actor": "visitor",
            "args": {},
            "before": {
              "count": 0,
              "flag": false
            },
            "after": {
              "count": 0,
              "flag": true
            },
            "allowed": true,
            "reason": "ALLOWED",
            "changes": [
              "flag"
            ],
            "locations": [
              {
                "side": "candidate",
                "path": [
                  "actions",
                  2,
                  "id"
                ],
                "line": 25,
                "column": 7
              },
              {
                "side": "candidate",
                "path": [
                  "actions",
                  2,
                  "guard"
                ],
                "line": 26,
                "column": 10
              },
              {
                "side": "candidate",
                "path": [
                  "actions",
                  2,
                  "effects",
                  0
                ],
                "line": 28,
                "column": 5
              }
            ]
          }
        ],
        "locations": [
          {
            "side": "candidate",
            "path": [
              "actions",
              2,
              "guard"
            ],
            "line": 26,
            "column": 10
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              0,
              "id"
            ],
            "line": 15,
            "column": 7
          }
        ],
        "causes": [
          {
            "side": "candidate",
            "path": [
              "actions",
              2,
              "guard"
            ],
            "line": 26,
            "column": 10
          }
        ],
        "causeAnalysis": {
          "first_violation_step": 1,
          "observation_sites": [
            {
              "side": "candidate",
              "path": [
                "actions",
                2,
                "guard"
              ],
              "line": 26,
              "column": 10
            },
            {
              "side": "candidate",
              "path": [
                "actions",
                0,
                "id"
              ],
              "line": 15,
              "column": 7
            }
          ],
          "direct_move": {
            "actor": "visitor",
            "action": "turn",
            "params": {}
          },
          "predecessors": [],
          "candidates": [
            {
              "side": "candidate",
              "path": [
                "actions",
                2,
                "guard"
              ],
              "line": 26,
              "column": 10
            }
          ],
          "minimal_sets": [],
          "scope": "Finite source interventions on the first violation's dynamic slice, up to two sites; original setup and obligations fixed. Source candidates under the inferred sibling assumption only.",
          "complete": false,
          "interventions_tested": 0,
          "protected_checked": 0,
          "interventions": []
        },
        "evidenceHash": "f72bbcda3f25b5265015d6be195d1257518971e2a68a0072a7c4138868b832c4",
        "matched": true
      }
    ],
    "coverage": {},
    "initial": {
      "visitor": {
        "state": {
          "count": 0,
          "flag": false
        },
        "reward": 0,
        "contribution": {
          "score": 0
        },
        "terminal": false
      }
    },
    "graph": {
      "nodes": [
        {
          "id": "reward",
          "label": "reward",
          "kind": "reward",
          "line": 32,
          "column": 3,
          "path": [
            "reward"
          ],
          "highlighted": false
        },
        {
          "id": "state:count",
          "label": "count",
          "kind": "state",
          "line": 7,
          "column": 5,
          "path": [
            "state",
            "count"
          ],
          "highlighted": false
        },
        {
          "id": "state:flag",
          "label": "flag",
          "kind": "state",
          "line": 12,
          "column": 5,
          "path": [
            "state",
            "flag"
          ],
          "highlighted": false
        },
        {
          "id": "contribution:score",
          "label": "score",
          "kind": "contribution",
          "line": 37,
          "column": 5,
          "path": [
            "contribution",
            "score"
          ],
          "highlighted": false
        },
        {
          "id": "action:weave",
          "label": "weave",
          "kind": "action",
          "line": 15,
          "column": 3,
          "path": [
            "actions",
            0
          ],
          "highlighted": false
        },
        {
          "id": "weave.effects.0",
          "label": "set flag",
          "kind": "rule",
          "line": 18,
          "column": 5,
          "path": [
            "actions",
            0,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "action:stamp",
          "label": "stamp",
          "kind": "action",
          "line": 20,
          "column": 3,
          "path": [
            "actions",
            1
          ],
          "highlighted": false
        },
        {
          "id": "stamp.effects.0",
          "label": "set flag",
          "kind": "rule",
          "line": 23,
          "column": 5,
          "path": [
            "actions",
            1,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "action:turn",
          "label": "turn",
          "kind": "action",
          "line": 25,
          "column": 3,
          "path": [
            "actions",
            2
          ],
          "highlighted": false
        },
        {
          "id": "turn.effects.0",
          "label": "set flag",
          "kind": "rule",
          "line": 28,
          "column": 5,
          "path": [
            "actions",
            2,
            "effects",
            0
          ],
          "highlighted": false
        }
      ],
      "edges": [
        {
          "source": "state:count",
          "target": "action:weave",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:weave",
          "target": "weave.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "weave.effects.0",
          "target": "state:flag",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:count",
          "target": "action:stamp",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:stamp",
          "target": "stamp.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "stamp.effects.0",
          "target": "state:flag",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:turn",
          "target": "turn.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "turn.effects.0",
          "target": "state:flag",
          "kind": "write",
          "highlighted": false
        }
      ],
      "cycles": [],
      "truncated": false
    }
  },
  "vip": {
    "title": "축제 VIP 초대 입장",
    "origin": "docs/optimization/2026-12-05/phase9-event-benchmark/inputs/models/p6f38a4f2e4.json",
    "model": {
      "schema_version": 1,
      "id": "event_edition",
      "actors": [
        "visitor"
      ],
      "state": {
        "registered": {
          "type": "bool",
          "initial": false
        },
        "invited": {
          "type": "bool",
          "initial": false
        },
        "drawn": {
          "type": "bool",
          "initial": false
        },
        "ticket": {
          "type": "bool",
          "initial": false
        },
        "inside": {
          "type": "bool",
          "initial": false
        }
      },
      "reward": {
        "min": 0,
        "max": 12,
        "initial": 0
      },
      "contribution": {
        "visits": {
          "min": 0,
          "max": 4,
          "initial": 0
        }
      },
      "actions": [
        {
          "id": "register",
          "guard": "not registered",
          "effects": [
            {
              "set": "registered",
              "value": true
            }
          ]
        },
        {
          "id": "present_invite",
          "guard": "not registered",
          "effects": [
            {
              "set": "registered",
              "value": true
            },
            {
              "set": "invited",
              "value": true
            }
          ]
        },
        {
          "id": "draw",
          "guard": "registered and not drawn",
          "effects": [
            {
              "set": "drawn",
              "value": true
            },
            {
              "set": "ticket",
              "value": true
            }
          ]
        },
        {
          "id": "enter",
          "guard": "registered and (ticket or invited)",
          "effects": [
            {
              "set": "inside",
              "value": true
            }
          ]
        }
      ],
      "normal_actions": [],
      "terminal": "inside",
      "invariants": [],
      "obligations": []
    },
    "source": "schema_version: 1\nid: event_edition\nactors:\n- visitor\nstate:\n  registered:\n    type: bool\n    initial: false\n  invited:\n    type: bool\n    initial: false\n  drawn:\n    type: bool\n    initial: false\n  ticket:\n    type: bool\n    initial: false\n  inside:\n    type: bool\n    initial: false\nreward:\n  min: 0\n  max: 12\n  initial: 0\ncontribution:\n  visits:\n    min: 0\n    max: 4\n    initial: 0\nactions:\n- id: register\n  guard: not registered\n  effects:\n  - set: registered\n    value: true\n- id: present_invite\n  guard: not registered\n  effects:\n  - set: registered\n    value: true\n  - set: invited\n    value: true\n- id: draw\n  guard: registered and not drawn\n  effects:\n  - set: drawn\n    value: true\n  - set: ticket\n    value: true\n- id: enter\n  guard: registered and (ticket or invited)\n  effects:\n  - set: inside\n    value: true\nnormal_actions: []\nterminal: inside\ninvariants: []\nobligations: []\n",
    "mode": "B",
    "contracts": [
      {
        "id": "entry_pass",
        "kind": "permission",
        "action": "enter",
        "expect": "ticket or invited",
        "criterion": "precondition",
        "source": "Admit holders of a drawn ticket or VIP invitation."
      },
      {
        "id": "draw_receipt",
        "kind": "transition",
        "action": "draw",
        "expect": "post_ticket",
        "source": "A drawn guest receives their entrance ticket."
      }
    ],
    "budget": {
      "depth": 24,
      "states": 12000,
      "seconds": 3.0,
      "transitions": 1000000
    },
    "options": {},
    "hash": "3d7714165c048fdcf60e1237e5cefadaeabd99f808fd626fbc117ac339879c32",
    "sourceHash": "43398e41e5ef3ea86405ad786ba7f359927e8ec36fc2c3bd2b7b6cee1329654f",
    "contractHash": "5fb79fcbe79595c4f09e5382c158255f44c8938593412a7623020b47de71d5ba",
    "status": "PROVEN",
    "extent": "exhaustive",
    "reason": "reachable_state_space_exhausted",
    "complete": true,
    "states": 8,
    "transitions": 32,
    "findings": [],
    "coverage": {
      "entry_pass": {
        "status": "exercised",
        "opportunities": 8,
        "antecedent_true": 8,
        "applications": 2,
        "checks": 2,
        "violations": 0,
        "executed_actions": [
          "enter"
        ],
        "checked_actions": [
          "enter"
        ],
        "checked_variables": [],
        "related_state_reached": true
      },
      "draw_receipt": {
        "status": "exercised",
        "opportunities": 2,
        "antecedent_true": 2,
        "applications": 2,
        "checks": 2,
        "violations": 0,
        "executed_actions": [
          "draw"
        ],
        "checked_actions": [
          "draw"
        ],
        "checked_variables": [
          "ticket"
        ],
        "related_state_reached": true
      }
    },
    "initial": {
      "visitor": {
        "state": {
          "drawn": false,
          "inside": false,
          "invited": false,
          "registered": false,
          "ticket": false
        },
        "reward": 0,
        "contribution": {
          "visits": 0
        },
        "terminal": false
      }
    },
    "graph": {
      "nodes": [
        {
          "id": "reward",
          "label": "reward",
          "kind": "reward",
          "line": 22,
          "column": 3,
          "path": [
            "reward"
          ],
          "highlighted": false
        },
        {
          "id": "state:drawn",
          "label": "drawn",
          "kind": "state",
          "line": 13,
          "column": 5,
          "path": [
            "state",
            "drawn"
          ],
          "highlighted": false
        },
        {
          "id": "state:inside",
          "label": "inside",
          "kind": "state",
          "line": 19,
          "column": 5,
          "path": [
            "state",
            "inside"
          ],
          "highlighted": false
        },
        {
          "id": "state:invited",
          "label": "invited",
          "kind": "state",
          "line": 10,
          "column": 5,
          "path": [
            "state",
            "invited"
          ],
          "highlighted": false
        },
        {
          "id": "state:registered",
          "label": "registered",
          "kind": "state",
          "line": 7,
          "column": 5,
          "path": [
            "state",
            "registered"
          ],
          "highlighted": false
        },
        {
          "id": "state:ticket",
          "label": "ticket",
          "kind": "state",
          "line": 16,
          "column": 5,
          "path": [
            "state",
            "ticket"
          ],
          "highlighted": false
        },
        {
          "id": "contribution:visits",
          "label": "visits",
          "kind": "contribution",
          "line": 27,
          "column": 5,
          "path": [
            "contribution",
            "visits"
          ],
          "highlighted": false
        },
        {
          "id": "action:register",
          "label": "register",
          "kind": "action",
          "line": 31,
          "column": 3,
          "path": [
            "actions",
            0
          ],
          "highlighted": false
        },
        {
          "id": "register.effects.0",
          "label": "set registered",
          "kind": "rule",
          "line": 34,
          "column": 5,
          "path": [
            "actions",
            0,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "action:present_invite",
          "label": "present_invite",
          "kind": "action",
          "line": 36,
          "column": 3,
          "path": [
            "actions",
            1
          ],
          "highlighted": false
        },
        {
          "id": "present_invite.effects.0",
          "label": "set registered",
          "kind": "rule",
          "line": 39,
          "column": 5,
          "path": [
            "actions",
            1,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "present_invite.effects.1",
          "label": "set invited",
          "kind": "rule",
          "line": 41,
          "column": 5,
          "path": [
            "actions",
            1,
            "effects",
            1
          ],
          "highlighted": false
        },
        {
          "id": "action:draw",
          "label": "draw",
          "kind": "action",
          "line": 43,
          "column": 3,
          "path": [
            "actions",
            2
          ],
          "highlighted": false
        },
        {
          "id": "draw.effects.0",
          "label": "set drawn",
          "kind": "rule",
          "line": 46,
          "column": 5,
          "path": [
            "actions",
            2,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "draw.effects.1",
          "label": "set ticket",
          "kind": "rule",
          "line": 48,
          "column": 5,
          "path": [
            "actions",
            2,
            "effects",
            1
          ],
          "highlighted": false
        },
        {
          "id": "action:enter",
          "label": "enter",
          "kind": "action",
          "line": 50,
          "column": 3,
          "path": [
            "actions",
            3
          ],
          "highlighted": false
        },
        {
          "id": "enter.effects.0",
          "label": "set inside",
          "kind": "rule",
          "line": 53,
          "column": 5,
          "path": [
            "actions",
            3,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "terminal",
          "label": "terminal",
          "kind": "constraint",
          "line": 56,
          "column": 11,
          "path": [
            "terminal"
          ],
          "highlighted": false
        }
      ],
      "edges": [
        {
          "source": "state:registered",
          "target": "action:register",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:register",
          "target": "register.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "register.effects.0",
          "target": "state:registered",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:registered",
          "target": "action:present_invite",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:present_invite",
          "target": "present_invite.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "present_invite.effects.0",
          "target": "state:registered",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:present_invite",
          "target": "present_invite.effects.1",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "present_invite.effects.1",
          "target": "state:invited",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:drawn",
          "target": "action:draw",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:registered",
          "target": "action:draw",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:draw",
          "target": "draw.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "draw.effects.0",
          "target": "state:drawn",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:draw",
          "target": "draw.effects.1",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "draw.effects.1",
          "target": "state:ticket",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:invited",
          "target": "action:enter",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:registered",
          "target": "action:enter",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:ticket",
          "target": "action:enter",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:enter",
          "target": "enter.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "enter.effects.0",
          "target": "state:inside",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "state:inside",
          "target": "terminal",
          "kind": "read",
          "highlighted": false
        }
      ],
      "cycles": [
        [
          "action:draw",
          "draw.effects.0",
          "state:drawn"
        ],
        [
          "action:present_invite",
          "action:register",
          "present_invite.effects.0",
          "register.effects.0",
          "state:registered"
        ]
      ],
      "truncated": false
    },
    "normalPath": {
      "moves": [
        {
          "actor": "visitor",
          "action": "present_invite"
        },
        {
          "actor": "visitor",
          "action": "enter"
        }
      ],
      "allowed": [
        true,
        true
      ],
      "final": {
        "visitor": {
          "state": {
            "drawn": false,
            "inside": true,
            "invited": true,
            "registered": true,
            "ticket": false
          },
          "reward": 0,
          "contribution": {
            "visits": 0
          }
        }
      }
    }
  },
  "game": {
    "title": "커넥트 포 · 마지막 네 칸",
    "origin": "examples/connect-four-endgame/model.yaml",
    "model": {
      "schema_version": 1,
      "id": "connect-four-endgame",
      "game": {
        "name": "커넥트 포 · 마지막 네 칸",
        "version": "교육용 변형 1",
        "description": "클래식 커넥트 포에서 38수 후의 공개 예시 국면이다. 금색의 차례 검사 하나를 의도적으로 빠뜨렸다. 전체 미사용 칸은 1·4·6·7열의 맨 위 칸이다. 시작 배치(위에서 아래, R 빨강, G 금색, . 빈칸): .RG.G.. / RGGRRGG / RRRGRRR / GGRGRGR / RGRGGRG / GGGRRGR",
        "roles": {
          "red": "빨강",
          "gold": "금색"
        },
        "components": [
          "7열 × 6행 격자",
          "빨간 원반",
          "금색 원반"
        ]
      },
      "actors": [
        "red",
        "gold"
      ],
      "state": {
        "turn": {
          "scope": "shared",
          "type": "enum",
          "values": [
            "red",
            "gold"
          ],
          "initial": "red"
        },
        "top_1": {
          "scope": "shared",
          "type": "enum",
          "values": [
            "empty",
            "red",
            "gold"
          ],
          "initial": "empty"
        },
        "top_4": {
          "scope": "shared",
          "type": "enum",
          "values": [
            "empty",
            "red",
            "gold"
          ],
          "initial": "empty"
        },
        "top_6": {
          "scope": "shared",
          "type": "enum",
          "values": [
            "empty",
            "red",
            "gold"
          ],
          "initial": "empty"
        },
        "top_7": {
          "scope": "shared",
          "type": "enum",
          "values": [
            "empty",
            "red",
            "gold"
          ],
          "initial": "empty"
        }
      },
      "reward": {
        "min": 0,
        "max": 0,
        "initial": 0
      },
      "contribution": {
        "moves": {
          "min": 0,
          "max": 0,
          "initial": 0
        }
      },
      "actions": [
        {
          "id": "drop_red",
          "actors": [
            "red"
          ],
          "description": "red 원반을 선택한 열의 맨 위 빈칸에 놓고 차례를 넘긴다.",
          "params": {
            "column": {
              "type": "enum",
              "values": [
                "c1",
                "c4",
                "c6",
                "c7"
              ],
              "initial": "c1"
            }
          },
          "guard": "turn == 'red' and ((column == 'c1' and top_1 == 'empty') or (column == 'c4' and top_4 == 'empty') or (column == 'c6' and top_6 == 'empty') or (column == 'c7' and top_7 == 'empty'))",
          "effects": [
            {
              "set": "top_1",
              "if": "column == 'c1'",
              "value": "'red'"
            },
            {
              "set": "top_4",
              "if": "column == 'c4'",
              "value": "'red'"
            },
            {
              "set": "top_6",
              "if": "column == 'c6'",
              "value": "'red'"
            },
            {
              "set": "top_7",
              "if": "column == 'c7'",
              "value": "'red'"
            },
            {
              "set": "turn",
              "value": "'gold'"
            }
          ]
        },
        {
          "id": "drop_gold",
          "actors": [
            "gold"
          ],
          "description": "gold 원반을 선택한 열의 맨 위 빈칸에 놓고 차례를 넘긴다.",
          "params": {
            "column": {
              "type": "enum",
              "values": [
                "c1",
                "c4",
                "c6",
                "c7"
              ],
              "initial": "c1"
            }
          },
          "guard": "(column == 'c1' and top_1 == 'empty') or (column == 'c4' and top_4 == 'empty') or (column == 'c6' and top_6 == 'empty') or (column == 'c7' and top_7 == 'empty')",
          "effects": [
            {
              "set": "top_1",
              "if": "column == 'c1'",
              "value": "'gold'"
            },
            {
              "set": "top_4",
              "if": "column == 'c4'",
              "value": "'gold'"
            },
            {
              "set": "top_6",
              "if": "column == 'c6'",
              "value": "'gold'"
            },
            {
              "set": "top_7",
              "if": "column == 'c7'",
              "value": "'gold'"
            },
            {
              "set": "turn",
              "value": "'red'"
            }
          ]
        }
      ],
      "normal_actions": [
        "drop_red",
        "drop_gold"
      ],
      "outcomes": [
        {
          "id": "red_four",
          "result": "win",
          "when": "active_player == 'red' and ((top_4 == 'red'))"
        },
        {
          "id": "gold_four",
          "result": "win",
          "when": "active_player == 'gold' and ((top_4 == 'gold' and top_6 == 'gold'))"
        },
        {
          "id": "full",
          "result": "draw",
          "when": "top_1 != 'empty' and top_4 != 'empty' and top_6 != 'empty' and top_7 != 'empty'"
        }
      ],
      "obligations": [
        {
          "id": "turn_red",
          "kind": "permission",
          "action": "drop_red",
          "actor": "red",
          "source": "참여자는 자기 차례에만 원반을 놓을 수 있다.",
          "when": "turn != active_player",
          "expect": false
        },
        {
          "id": "turn_gold",
          "kind": "permission",
          "action": "drop_gold",
          "actor": "gold",
          "source": "참여자는 자기 차례에만 원반을 놓을 수 있다.",
          "when": "turn != active_player",
          "expect": false
        }
      ]
    },
    "source": "schema_version: 1\nid: connect-four-endgame\ngame:\n  name: 커넥트 포 · 마지막 네 칸\n  version: 교육용 변형 1\n  description: '클래식 커넥트 포에서 38수 후의 공개 예시 국면이다. 금색의 차례 검사 하나를 의도적으로 빠뜨렸다. 전체 미사용 칸은\n    1·4·6·7열의 맨 위 칸이다. 시작 배치(위에서 아래, R 빨강, G 금색, . 빈칸): .RG.G.. / RGGRRGG / RRRGRRR\n    / GGRGRGR / RGRGGRG / GGGRRGR'\n  roles:\n    red: 빨강\n    gold: 금색\n  components:\n  - 7열 × 6행 격자\n  - 빨간 원반\n  - 금색 원반\nactors:\n- red\n- gold\nstate:\n  turn:\n    scope: shared\n    type: enum\n    values:\n    - red\n    - gold\n    initial: red\n  top_1:\n    scope: shared\n    type: enum\n    values:\n    - empty\n    - red\n    - gold\n    initial: empty\n  top_4:\n    scope: shared\n    type: enum\n    values:\n    - empty\n    - red\n    - gold\n    initial: empty\n  top_6:\n    scope: shared\n    type: enum\n    values:\n    - empty\n    - red\n    - gold\n    initial: empty\n  top_7:\n    scope: shared\n    type: enum\n    values:\n    - empty\n    - red\n    - gold\n    initial: empty\nreward:\n  min: 0\n  max: 0\n  initial: 0\ncontribution:\n  moves:\n    min: 0\n    max: 0\n    initial: 0\nactions:\n- id: drop_red\n  actors:\n  - red\n  description: red 원반을 선택한 열의 맨 위 빈칸에 놓고 차례를 넘긴다.\n  params:\n    column:\n      type: enum\n      values:\n      - c1\n      - c4\n      - c6\n      - c7\n      initial: c1\n  guard: turn == 'red' and ((column == 'c1' and top_1 == 'empty') or (column == 'c4'\n    and top_4 == 'empty') or (column == 'c6' and top_6 == 'empty') or (column == 'c7'\n    and top_7 == 'empty'))\n  effects:\n  - set: top_1\n    if: column == 'c1'\n    value: '''red'''\n  - set: top_4\n    if: column == 'c4'\n    value: '''red'''\n  - set: top_6\n    if: column == 'c6'\n    value: '''red'''\n  - set: top_7\n    if: column == 'c7'\n    value: '''red'''\n  - set: turn\n    value: '''gold'''\n- id: drop_gold\n  actors:\n  - gold\n  description: gold 원반을 선택한 열의 맨 위 빈칸에 놓고 차례를 넘긴다.\n  params:\n    column:\n      type: enum\n      values:\n      - c1\n      - c4\n      - c6\n      - c7\n      initial: c1\n  guard: (column == 'c1' and top_1 == 'empty') or (column == 'c4' and top_4 == 'empty')\n    or (column == 'c6' and top_6 == 'empty') or (column == 'c7' and top_7 == 'empty')\n  effects:\n  - set: top_1\n    if: column == 'c1'\n    value: '''gold'''\n  - set: top_4\n    if: column == 'c4'\n    value: '''gold'''\n  - set: top_6\n    if: column == 'c6'\n    value: '''gold'''\n  - set: top_7\n    if: column == 'c7'\n    value: '''gold'''\n  - set: turn\n    value: '''red'''\nnormal_actions:\n- drop_red\n- drop_gold\noutcomes:\n- id: red_four\n  result: win\n  when: active_player == 'red' and ((top_4 == 'red'))\n- id: gold_four\n  result: win\n  when: active_player == 'gold' and ((top_4 == 'gold' and top_6 == 'gold'))\n- id: full\n  result: draw\n  when: top_1 != 'empty' and top_4 != 'empty' and top_6 != 'empty' and top_7 != 'empty'\nobligations:\n- id: turn_red\n  kind: permission\n  action: drop_red\n  actor: red\n  source: 참여자는 자기 차례에만 원반을 놓을 수 있다.\n  when: turn != active_player\n  expect: false\n- id: turn_gold\n  kind: permission\n  action: drop_gold\n  actor: gold\n  source: 참여자는 자기 차례에만 원반을 놓을 수 있다.\n  when: turn != active_player\n  expect: false\n",
    "mode": "A",
    "contracts": [],
    "budget": {
      "depth": 24,
      "states": 12000,
      "seconds": 3.0,
      "transitions": 1000000
    },
    "options": {},
    "hash": "31f8cc875bb05525275f9fccfd04bed6c33073406ba930da3c294097687cc12b",
    "sourceHash": "032c48fc24d166920d282686180ddbdeed789162d0ddb7f8ee02eb8426ccb077",
    "contractHash": "5bcfe8013b310a0abc95e123bcec200659ed916d9c63e1297f6967c4c3a43c18",
    "status": "CONFIRMED",
    "extent": "exhaustive",
    "reason": "reachable_state_space_exhausted",
    "complete": true,
    "states": 85,
    "transitions": 680,
    "findings": [
      {
        "id": "finding-5a5d9dc5e022239fa339aeb236558570beb8af3feffe2527506895c6c4a7fbbf",
        "title": "금색의 차례 조건 위반",
        "property": "turn_gold",
        "kind": "permission",
        "certainty": "CONFIRMED",
        "basis": "explicit",
        "condition": {
          "id": "turn_gold",
          "kind": "permission",
          "basis": "intent",
          "source": "참여자는 자기 차례에만 원반을 놓을 수 있다.",
          "expect": false,
          "when": "turn != active_player",
          "actor": "gold",
          "action": "drop_gold",
          "params": {},
          "within": null,
          "exempt_when": false,
          "fields": [],
          "weights": {},
          "balance": 0,
          "limit": null,
          "reset_action": null
        },
        "expected": false,
        "observed": true,
        "observations": {
          "active_player": "gold",
          "step_reason": "ALLOWED",
          "turn": "red"
        },
        "step": 1,
        "steps": [
          {
            "action": "drop_gold",
            "actor": "gold",
            "args": {
              "column": "c1"
            },
            "before": {
              "top_1": "empty",
              "top_4": "empty",
              "top_6": "empty",
              "top_7": "empty",
              "turn": "red"
            },
            "after": {
              "top_1": "gold",
              "top_4": "empty",
              "top_6": "empty",
              "top_7": "empty",
              "turn": "red"
            },
            "allowed": true,
            "reason": "ALLOWED",
            "changes": [
              "top_1"
            ],
            "locations": [
              {
                "side": "candidate",
                "path": [
                  "actions",
                  1,
                  "id"
                ],
                "line": 100,
                "column": 7
              },
              {
                "side": "candidate",
                "path": [
                  "actions",
                  1,
                  "guard"
                ],
                "line": 113,
                "column": 10
              },
              {
                "side": "candidate",
                "path": [
                  "actions",
                  1,
                  "effects",
                  0
                ],
                "line": 116,
                "column": 5
              },
              {
                "side": "candidate",
                "path": [
                  "actions",
                  1,
                  "effects",
                  1
                ],
                "line": 119,
                "column": 5
              },
              {
                "side": "candidate",
                "path": [
                  "actions",
                  1,
                  "effects",
                  2
                ],
                "line": 122,
                "column": 5
              },
              {
                "side": "candidate",
                "path": [
                  "actions",
                  1,
                  "effects",
                  3
                ],
                "line": 125,
                "column": 5
              },
              {
                "side": "candidate",
                "path": [
                  "actions",
                  1,
                  "effects",
                  4
                ],
                "line": 128,
                "column": 5
              }
            ]
          }
        ],
        "locations": [
          {
            "side": "candidate",
            "path": [
              "obligations",
              1
            ],
            "line": 151,
            "column": 3
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              1,
              "guard"
            ],
            "line": 113,
            "column": 10
          },
          {
            "side": "candidate",
            "path": [
              "state",
              "top_1",
              "initial"
            ],
            "line": 34,
            "column": 14
          }
        ],
        "causes": [
          {
            "side": "candidate",
            "path": [
              "actions",
              1,
              "guard"
            ],
            "line": 113,
            "column": 10
          },
          {
            "side": "candidate",
            "path": [
              "state",
              "top_1",
              "initial"
            ],
            "line": 34,
            "column": 14
          },
          {
            "side": "candidate",
            "path": [
              "state",
              "turn",
              "initial"
            ],
            "line": 26,
            "column": 14
          },
          {
            "side": "candidate",
            "path": [
              "actions",
              1,
              "actors"
            ],
            "line": 102,
            "column": 3
          }
        ],
        "causeAnalysis": {
          "first_violation_step": 1,
          "observation_sites": [
            {
              "side": "candidate",
              "path": [
                "obligations",
                1
              ],
              "line": 151,
              "column": 3
            }
          ],
          "direct_move": {
            "actor": "gold",
            "action": "drop_gold",
            "params": {
              "column": "c1"
            }
          },
          "predecessors": [],
          "candidates": [
            {
              "side": "candidate",
              "path": [
                "actions",
                1,
                "guard"
              ],
              "line": 113,
              "column": 10
            },
            {
              "side": "candidate",
              "path": [
                "state",
                "top_1",
                "initial"
              ],
              "line": 34,
              "column": 14
            },
            {
              "side": "candidate",
              "path": [
                "state",
                "turn",
                "initial"
              ],
              "line": 26,
              "column": 14
            },
            {
              "side": "candidate",
              "path": [
                "actions",
                1,
                "actors"
              ],
              "line": 102,
              "column": 3
            }
          ],
          "minimal_sets": [
            [
              {
                "side": "candidate",
                "path": [
                  "actions",
                  1,
                  "guard"
                ],
                "line": 113,
                "column": 10
              }
            ]
          ],
          "scope": "Finite source interventions on the first violation's dynamic slice, up to two sites; original setup and obligations fixed.",
          "complete": true,
          "interventions_tested": 2,
          "protected_checked": 0,
          "interventions": [
            {
              "edits": [
                {
                  "path": [
                    "actions",
                    1,
                    "guard"
                  ],
                  "before": "(column == 'c1' and top_1 == 'empty') or (column == 'c4' and top_4 == 'empty') or (column == 'c6' and top_6 == 'empty') or (column == 'c7' and top_7 == 'empty')",
                  "after": "((((column == 'c1') and (top_1 == 'empty')) or ((column == 'c4') and (top_4 == 'empty')) or ((column == 'c6') and (top_6 == 'empty')) or ((column == 'c7') and (top_7 == 'empty')))) and ((not (((turn != active_player)))) or (false))"
                }
              ],
              "protected_scenarios": 37,
              "contract_states": 29,
              "contract_transitions": 232
            }
          ]
        },
        "evidenceHash": "5a5d9dc5e022239fa339aeb236558570beb8af3feffe2527506895c6c4a7fbbf",
        "matched": true
      }
    ],
    "coverage": {},
    "initial": {
      "gold": {
        "state": {
          "top_1": "empty",
          "top_4": "empty",
          "top_6": "empty",
          "top_7": "empty",
          "turn": "red"
        },
        "reward": 0,
        "contribution": {
          "moves": 0
        },
        "terminal": false
      },
      "red": {
        "state": {
          "top_1": "empty",
          "top_4": "empty",
          "top_6": "empty",
          "top_7": "empty",
          "turn": "red"
        },
        "reward": 0,
        "contribution": {
          "moves": 0
        },
        "terminal": false
      }
    },
    "graph": {
      "nodes": [
        {
          "id": "reward",
          "label": "reward",
          "kind": "reward",
          "line": 60,
          "column": 3,
          "path": [
            "reward"
          ],
          "highlighted": false
        },
        {
          "id": "state:top_1",
          "label": "top_1",
          "kind": "state",
          "line": 28,
          "column": 5,
          "path": [
            "state",
            "top_1"
          ],
          "highlighted": false
        },
        {
          "id": "state:top_4",
          "label": "top_4",
          "kind": "state",
          "line": 36,
          "column": 5,
          "path": [
            "state",
            "top_4"
          ],
          "highlighted": false
        },
        {
          "id": "state:top_6",
          "label": "top_6",
          "kind": "state",
          "line": 44,
          "column": 5,
          "path": [
            "state",
            "top_6"
          ],
          "highlighted": false
        },
        {
          "id": "state:top_7",
          "label": "top_7",
          "kind": "state",
          "line": 52,
          "column": 5,
          "path": [
            "state",
            "top_7"
          ],
          "highlighted": false
        },
        {
          "id": "state:turn",
          "label": "turn",
          "kind": "state",
          "line": 21,
          "column": 5,
          "path": [
            "state",
            "turn"
          ],
          "highlighted": false
        },
        {
          "id": "contribution:moves",
          "label": "moves",
          "kind": "contribution",
          "line": 65,
          "column": 5,
          "path": [
            "contribution",
            "moves"
          ],
          "highlighted": false
        },
        {
          "id": "action:drop_red",
          "label": "drop_red",
          "kind": "action",
          "line": 69,
          "column": 3,
          "path": [
            "actions",
            0
          ],
          "highlighted": false
        },
        {
          "id": "param:drop_red:column",
          "label": "column",
          "kind": "parameter",
          "line": 75,
          "column": 7,
          "path": [
            "actions",
            0,
            "params",
            "column"
          ],
          "highlighted": false
        },
        {
          "id": "drop_red.effects.0",
          "label": "set top_1",
          "kind": "rule",
          "line": 86,
          "column": 5,
          "path": [
            "actions",
            0,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "drop_red.effects.1",
          "label": "set top_4",
          "kind": "rule",
          "line": 89,
          "column": 5,
          "path": [
            "actions",
            0,
            "effects",
            1
          ],
          "highlighted": false
        },
        {
          "id": "drop_red.effects.2",
          "label": "set top_6",
          "kind": "rule",
          "line": 92,
          "column": 5,
          "path": [
            "actions",
            0,
            "effects",
            2
          ],
          "highlighted": false
        },
        {
          "id": "drop_red.effects.3",
          "label": "set top_7",
          "kind": "rule",
          "line": 95,
          "column": 5,
          "path": [
            "actions",
            0,
            "effects",
            3
          ],
          "highlighted": false
        },
        {
          "id": "drop_red.effects.4",
          "label": "set turn",
          "kind": "rule",
          "line": 98,
          "column": 5,
          "path": [
            "actions",
            0,
            "effects",
            4
          ],
          "highlighted": false
        },
        {
          "id": "action:drop_gold",
          "label": "drop_gold",
          "kind": "action",
          "line": 100,
          "column": 3,
          "path": [
            "actions",
            1
          ],
          "highlighted": false
        },
        {
          "id": "param:drop_gold:column",
          "label": "column",
          "kind": "parameter",
          "line": 106,
          "column": 7,
          "path": [
            "actions",
            1,
            "params",
            "column"
          ],
          "highlighted": false
        },
        {
          "id": "drop_gold.effects.0",
          "label": "set top_1",
          "kind": "rule",
          "line": 116,
          "column": 5,
          "path": [
            "actions",
            1,
            "effects",
            0
          ],
          "highlighted": false
        },
        {
          "id": "drop_gold.effects.1",
          "label": "set top_4",
          "kind": "rule",
          "line": 119,
          "column": 5,
          "path": [
            "actions",
            1,
            "effects",
            1
          ],
          "highlighted": false
        },
        {
          "id": "drop_gold.effects.2",
          "label": "set top_6",
          "kind": "rule",
          "line": 122,
          "column": 5,
          "path": [
            "actions",
            1,
            "effects",
            2
          ],
          "highlighted": false
        },
        {
          "id": "drop_gold.effects.3",
          "label": "set top_7",
          "kind": "rule",
          "line": 125,
          "column": 5,
          "path": [
            "actions",
            1,
            "effects",
            3
          ],
          "highlighted": false
        },
        {
          "id": "drop_gold.effects.4",
          "label": "set turn",
          "kind": "rule",
          "line": 128,
          "column": 5,
          "path": [
            "actions",
            1,
            "effects",
            4
          ],
          "highlighted": false
        },
        {
          "id": "outcomes.0",
          "label": "red_four",
          "kind": "constraint",
          "line": 134,
          "column": 3,
          "path": [
            "outcomes",
            0
          ],
          "highlighted": false
        },
        {
          "id": "actor:active_player",
          "label": "active_player",
          "kind": "actor",
          "line": 17,
          "column": 1,
          "path": [
            "actors"
          ],
          "highlighted": false
        },
        {
          "id": "outcomes.1",
          "label": "gold_four",
          "kind": "constraint",
          "line": 137,
          "column": 3,
          "path": [
            "outcomes",
            1
          ],
          "highlighted": false
        },
        {
          "id": "outcomes.2",
          "label": "full",
          "kind": "constraint",
          "line": 140,
          "column": 3,
          "path": [
            "outcomes",
            2
          ],
          "highlighted": false
        },
        {
          "id": "view:outcome",
          "label": "승패",
          "kind": "constraint",
          "line": 134,
          "column": 1,
          "path": [
            "outcomes"
          ],
          "highlighted": false
        },
        {
          "id": "obligations.0",
          "label": "turn_red",
          "kind": "constraint",
          "line": 144,
          "column": 3,
          "path": [
            "obligations",
            0
          ],
          "highlighted": false
        },
        {
          "id": "obligations.1",
          "label": "turn_gold",
          "kind": "constraint",
          "line": 151,
          "column": 3,
          "path": [
            "obligations",
            1
          ],
          "highlighted": false
        }
      ],
      "edges": [
        {
          "source": "param:drop_red:column",
          "target": "action:drop_red",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:top_1",
          "target": "action:drop_red",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:top_4",
          "target": "action:drop_red",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:top_6",
          "target": "action:drop_red",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:top_7",
          "target": "action:drop_red",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:turn",
          "target": "action:drop_red",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:drop_red",
          "target": "drop_red.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "param:drop_red:column",
          "target": "drop_red.effects.0",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "drop_red.effects.0",
          "target": "state:top_1",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:drop_red",
          "target": "drop_red.effects.1",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "param:drop_red:column",
          "target": "drop_red.effects.1",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "drop_red.effects.1",
          "target": "state:top_4",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:drop_red",
          "target": "drop_red.effects.2",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "param:drop_red:column",
          "target": "drop_red.effects.2",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "drop_red.effects.2",
          "target": "state:top_6",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:drop_red",
          "target": "drop_red.effects.3",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "param:drop_red:column",
          "target": "drop_red.effects.3",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "drop_red.effects.3",
          "target": "state:top_7",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:drop_red",
          "target": "drop_red.effects.4",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "drop_red.effects.4",
          "target": "state:turn",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "param:drop_gold:column",
          "target": "action:drop_gold",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:top_1",
          "target": "action:drop_gold",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:top_4",
          "target": "action:drop_gold",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:top_6",
          "target": "action:drop_gold",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:top_7",
          "target": "action:drop_gold",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:drop_gold",
          "target": "drop_gold.effects.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "param:drop_gold:column",
          "target": "drop_gold.effects.0",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "drop_gold.effects.0",
          "target": "state:top_1",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:drop_gold",
          "target": "drop_gold.effects.1",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "param:drop_gold:column",
          "target": "drop_gold.effects.1",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "drop_gold.effects.1",
          "target": "state:top_4",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:drop_gold",
          "target": "drop_gold.effects.2",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "param:drop_gold:column",
          "target": "drop_gold.effects.2",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "drop_gold.effects.2",
          "target": "state:top_6",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:drop_gold",
          "target": "drop_gold.effects.3",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "param:drop_gold:column",
          "target": "drop_gold.effects.3",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "drop_gold.effects.3",
          "target": "state:top_7",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "action:drop_gold",
          "target": "drop_gold.effects.4",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "drop_gold.effects.4",
          "target": "state:turn",
          "kind": "write",
          "highlighted": false
        },
        {
          "source": "actor:active_player",
          "target": "outcomes.0",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:top_4",
          "target": "outcomes.0",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "actor:active_player",
          "target": "outcomes.1",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:top_4",
          "target": "outcomes.1",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:top_6",
          "target": "outcomes.1",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:top_1",
          "target": "outcomes.2",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:top_4",
          "target": "outcomes.2",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:top_6",
          "target": "outcomes.2",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:top_7",
          "target": "outcomes.2",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "outcomes.0",
          "target": "view:outcome",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "outcomes.1",
          "target": "view:outcome",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "outcomes.2",
          "target": "view:outcome",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:drop_red",
          "target": "obligations.0",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "actor:active_player",
          "target": "obligations.0",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:turn",
          "target": "obligations.0",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "action:drop_gold",
          "target": "obligations.1",
          "kind": "trigger",
          "highlighted": false
        },
        {
          "source": "actor:active_player",
          "target": "obligations.1",
          "kind": "read",
          "highlighted": false
        },
        {
          "source": "state:turn",
          "target": "obligations.1",
          "kind": "read",
          "highlighted": false
        }
      ],
      "cycles": [
        [
          "action:drop_gold",
          "action:drop_red",
          "drop_gold.effects.0",
          "drop_gold.effects.1",
          "drop_gold.effects.2",
          "drop_gold.effects.3",
          "drop_gold.effects.4",
          "drop_red.effects.0",
          "drop_red.effects.1",
          "drop_red.effects.2",
          "drop_red.effects.3",
          "drop_red.effects.4",
          "state:top_1",
          "state:top_4",
          "state:top_6",
          "state:top_7",
          "state:turn"
        ]
      ],
      "truncated": false
    }
  }
};
