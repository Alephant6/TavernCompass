//! Observations kept without their zeros, which are more than four fifths of them: a decision takes a fifth of the memory,
//! so a run fits a computer that has little to spare, and a round's samples change hands without being copied.
use half::f16;
use hsbg_engine::actions::N_ACTIONS;

/// The parts, in values of 16 bits: floats, cards, bias. Each begins a block of 64 of its own.
const PARTS: [usize; 3] = [crate::NET_FLOATS, crate::NET_CARDS, N_ACTIONS];
const BLOCKS: usize = PARTS[0].div_ceil(64) + PARTS[1].div_ceil(64) + PARTS[2].div_ceil(64);
const LEGAL: usize = N_ACTIONS.div_ceil(64);

/// Which values are not zero (a bit each) and which actions are legal; then those values, in order.
#[derive(Clone)]
pub struct Packed {
    at: Box<([u64; BLOCKS], [u64; LEGAL])>,
    values: Box<[u16]>,
}

impl Packed {
    pub fn new(floats: &[f16], cards: &[u16], bias: &[f16], mask: &[bool]) -> Self {
        assert_eq!([floats.len(), cards.len(), bias.len(), mask.len()], [PARTS[0], PARTS[1], PARTS[2], N_ACTIONS]);
        let bits = |x: f16| x.to_bits();
        let mut at = Box::new(([0; BLOCKS], [0; LEGAL]));
        let mut values = Vec::with_capacity(1024);
        let mut block = at.0.iter_mut();
        let mut add = |x: &mut dyn Iterator<Item = u16>, len: usize| {
            for b in block.by_ref().take(len.div_ceil(64)) {
                for (i, v) in (&mut *x).take(64).enumerate() {
                    if v != 0 {
                        *b |= 1 << i;
                        values.push(v);
                    }
                }
            }
        };
        add(&mut floats.iter().map(|&x| bits(x)), PARTS[0]);
        add(&mut cards.iter().copied(), PARTS[1]);
        add(&mut bias.iter().map(|&x| bits(x)), PARTS[2]);
        for (i, _) in mask.iter().enumerate().filter(|x| *x.1) {
            at.1[i / 64] |= 1 << (i % 64);
        }
        Self { at, values: values.into() }
    }

    /// Part `k` as it was, into `out`.
    fn part(&self, k: usize, out: &mut [u16]) {
        let first: usize = PARTS[..k].iter().map(|n| n.div_ceil(64)).sum();
        let mut next = self.at.0[..first].iter().map(|b| b.count_ones() as usize).sum::<usize>();
        out.fill(0);
        for (to, &b) in out.chunks_mut(64).zip(&self.at.0[first..]) {
            let mut left = b;
            while left != 0 {
                to[left.trailing_zeros() as usize] = self.values[next];
                next += 1;
                left &= left - 1;
            }
        }
    }

    pub fn floats(&self, out: &mut [u16]) {
        self.part(0, out);
    }
    pub fn cards(&self, out: &mut [u16]) {
        self.part(1, out);
    }
    pub fn bias(&self, out: &mut [u16]) {
        self.part(2, out);
    }
    pub fn mask(&self, out: &mut [bool]) {
        for (i, x) in out.iter_mut().enumerate() {
            *x = self.at.1[i / 64] >> (i % 64) & 1 == 1;
        }
    }
}
