// Each test is [single JSON input, expected JSON output].
export const cases = {
  intervals: [
    'Merge overlapping or touching [start,end] time intervals into sorted disjoint pairs. Input may be unsorted.',
    [
      [
        [
          [2, 4],
          [1, 2],
        ],
        [[1, 4]],
      ],
      [
        [
          [1, 2],
          [4, 7],
        ],
        [
          [1, 2],
          [4, 7],
        ],
      ],
    ],
    [
      [[], []],
      [
        [
          [3, 9],
          [4, 5],
          [1, 3],
        ],
        [[1, 9]],
      ],
      [
        [
          [10, 11],
          [2, 3],
        ],
        [
          [2, 3],
          [10, 11],
        ],
      ],
      [
        [
          [-2, 0],
          [0, 0],
          [0, 3],
        ],
        [[-2, 3]],
      ],
      [
        [
          [1, 4],
          [1, 4],
        ],
        [[1, 4]],
      ],
    ],
  ],
  inventory: [
    'Given an array of {sku,qty} events, sum quantities by exact sku. Return an array of [sku,total] in first appearance order. Include zero totals.',
    [
      [
        [
          { sku: 'b', qty: 2 },
          { sku: 'b', qty: -1 },
        ],
        [['b', 1]],
      ],
      [[], []],
    ],
    [
      [
        [
          { sku: '10', qty: 2 },
          { sku: '2', qty: 0 },
        ],
        [
          ['10', 2],
          ['2', 0],
        ],
      ],
      [
        [
          { sku: 'x', qty: 1 },
          { sku: 'X', qty: -2 },
          { sku: 'x', qty: -1 },
        ],
        [
          ['x', 0],
          ['X', -2],
        ],
      ],
      ...['constructor', '__proto__', ''].map((s) => [
        [{ sku: s, qty: 3 }],
        [[s, 3]],
      ]),
    ],
  ],
  versions: [
    'Compare two dot-separated version strings supplied in an array. Return -1 if first is lower, 1 if higher, else 0. Components are nonnegative safe integers. Treat missing trailing components as zero.',
    [
      [['1.10', '1.2'], 1],
      [['2', '2.0'], 0],
    ],
    [
      [['0.0.1', '0.1'], -1],
      [['3.0.1', '3'], 1],
      [['01.02', '1.2'], 0],
      [['10', '2.99'], 1],
      [['1', '1.0.0.1'], -1],
    ],
  ],
  windows: [
    'Given {values:integer[],k:positive integer}, return sums of all contiguous windows of length k in order. Return [] when k exceeds length. Use linear time.',
    [
      [{ values: [1, 2, 3], k: 2 }, [3, 5]],
      [{ values: [5], k: 2 }, []],
    ],
    [
      [{ values: [], k: 1 }, []],
      [{ values: [-2, 0, 3], k: 1 }, [-2, 0, 3]],
      [{ values: [3, -4, 2], k: 3 }, [1]],
      [{ values: [0, 0, 0], k: 2 }, [0, 0]],
      [{ values: [1, 2, -3, 4, 5], k: 3 }, [0, 3, 6]],
    ],
  ],
}
