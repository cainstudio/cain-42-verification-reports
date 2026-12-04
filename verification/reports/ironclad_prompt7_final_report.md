# Ironclad Prompt 7 Final Report

Commit `679344a4620c876c598b28c9aa2c16bec7b04b13` · 2026-10-09T19:46:39Z.

## Isolated four-process socket cluster (REAL engine, TCP loopback)
{
  "clean": {
    "trials": 1,
    "safety_ok": true,
    "commits": {
      "node-1": 1,
      "node-2": 1,
      "node-3": 1,
      "node-4": 1
    },
    "distinct_state_roots": [
      "c6b7bc6a2ec453de7d65bc6926a28b0ae06f721d7e47f22a70d47eb7acb1ddce"
    ],
    "views": {
      "node-1": {
        "node_id": "node-1",
        "commit_index": 1,
        "view": 0,
        "application_state_hash": "c6b7bc6a2ec453de7d65bc6926a28b0ae06f721d7e47f22a70d47eb7acb1ddce"
      },
      "node-2": {
        "node_id": "node-2",
        "commit_index": 1,
        "view": 0,
        "application_state_hash": "c6b7bc6a2ec453de7d65bc6926a28b0ae06f721d7e47f22a70d47eb7acb1ddce"
      },
      "node-3": {
        "node_id": "node-3",
        "commit_index": 1,
        "view": 0,
        "application_state_hash": "c6b7bc6a2ec453de7d65bc6926a28b0ae06f721d7e47f22a70d47eb7acb1ddce"
      },
      "node-4": {
        "node_id": "node-4",
        "commit_index": 1,
        "view": 0,
        "application_state_hash": "c6b7bc6a2ec453de7d65bc6926a28b0ae06f721d7e47f22a70d47eb7acb1ddce"
      }
    },
    "errors": []
  },
  "one_follower_crashed": {
    "trials": 1,
    "safety_ok": true,
    "commits": {
      "node-1": 1,
      "node-2": 1,
      "node-3": 1
    },
    "distinct_state_roots": [
      "07459580e39f89e9baad00fe1df80d12482bedd9b819567d6cb6302c84dba569"
    ],
    "views": {
      "node-1": {
        "node_id": "node-1",
        "commit_index": 1,
        "view": 0,
        "application_state_hash": "07459580e39f89e9baad00fe1df80d12482bedd9b819567d6cb6302c84dba569"
      },
      "node-2": {
        "node_id": "node-2",
        "commit_index": 1,
        "view": 0,
        "application_state_hash": "07459580e39f89e9baad00fe1df80d12482bedd9b819567d6cb6302c84dba569"
      },
      "node-3": {
        "node_id": "node-3",
        "commit_index": 1,
        "view": 0,
        "application_state_hash": "07459580e39f89e9baad00fe1df80d12482bedd9b819567d6cb6302c84dba569"
      }
    },
    "errors": []
  },
  "two_followers_crashed": {
    "trials": 1,
    "safety_ok": true,
    "commits": {
      "node-1": 0,
      "node-2": 0
    },
    "distinct_state_roots": null,
    "views": {
      "node-1": {
        "node_id": "node-1",
        "commit_index": 0,
        "view": 0,
        "application_state_hash": "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"
      },
      "node-2": {
        "node_id": "node-2",
        "commit_index": 0,
        "view": 0,
        "application_state_hash": "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"
      }
    },
    "errors": []
  },
  "primary_crashed": {
    "trials": 1,
    "safety_ok": true,
    "commits": {
      "node-2": 0,
      "node-3": 0,
      "node-4": 0
    },
    "distinct_state_roots": null,
    "views": {
      "node-2": {
        "node_id": "node-2",
        "commit_index": 0,
        "view": 0,
        "application_state_hash": "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"
      },
      "node-3": {
        "node_id": "node-3",
        "commit_index": 0,
        "view": 0,
        "application_state_hash": "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"
      },
      "node-4": {
        "node_id": "node-4",
        "commit_index": 0,
        "view": 0,
        "application_state_hash": "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"
      }
    },
    "errors": []
  },
  "view_change": {
    "trials": 1,
    "safety_ok": true,
    "commits": {
      "node-1": 1,
      "node-2": 1,
      "node-3": 1,
      "node-4": 1
    },
    "distinct_state_roots": [
      "90e067fc6218d5fe60200e2eba97869256940cd21c82e45f32b2722de4773efb"
    ],
    "views": {
      "node-1": 4,
      "node-2": 4,
      "node-3": 4,
      "node-4": 4
    },
    "errors": []
  },
  "duplicate_submit": {
    "trials": 1,
    "safety_ok": true,
    "commits": {
      "node-1": 1,
      "node-2": 1,
      "node-3": 1,
      "node-4": 1
    },
    "distinct_state_roots": [
      "3fc9434bf4f9102553d418cfda6db19bed1a83bc4fc11a91050aefd02eadeae1"
    ],
    "views": {
      "node-1": {
        "node_id": "node-1",
        "commit_index": 1,
        "view": 0,
        "application_state_hash": "3fc9434bf4f9102553d418cfda6db19bed1a83bc4fc11a91050aefd02eadeae1"
      },
      "node-2": {
        "node_id": "node-2",
        "commit_index": 1,
        "view": 0,
        "application_state_hash": "3fc9434bf4f9102553d418cfda6db19bed1a83bc4fc11a91050aefd02eadeae1"
      },
      "node-3": {
        "node_id": "node-3",
        "commit_index": 1,
        "view": 0,
        "application_state_hash": "3fc9434bf4f9102553d418cfda6db19bed1a83bc4fc11a91050aefd02eadeae1"
      },
      "node-4": {
        "node_id": "node-4",
        "commit_index": 1,
        "view": 0,
        "application_state_hash": "3fc9434bf4f9102553d418cfda6db19bed1a83bc4fc11a91050aefd02eadeae1"
      }
    },
    "errors": []
  },
  "invalid_signature": {
    "trials": 1,
    "safety_ok": true,
    "commits": 0,
    "distinct_state_roots": [],
    "views": null,
    "errors": []
  },
  "stale_view": {
    "trials": 1,
    "safety_ok": true,
    "commits": 0,
    "distinct_state_roots": [],
    "views": null,
    "errors": []
  }
}

Safety held in every executed scenario; liveness was lost exactly when no quorum/proposal existed.
**Four processes on one host are not four independent failure domains. A finite campaign is not a proof.**

## Gates
- A baseline integrity: PASS
- B isolated 4-process socket cluster: **PASS (1 trial/scenario)**
- C fault matrix: **PARTIAL** (6 of 25 scenarios executed)
- D authorization-to-effect: **PARTIAL** (mock only)
- E kit adversarial + mutation: PASS (6 adversarial tests; 9/9 mutations killed in-tree)
- F catalog reconciled: PASS (8,324; validator VALID)
- G atlas: **BLOCKED** (unresolved)
- H clean-release reproduction: PASS
- I defect exposure: **PARTIAL** (NOT_ESTABLISHED)
- J independent review: **PENDING**
- K soak: **NOT_ASSESSED**
- L production enforcement: **UNVERIFIED**
