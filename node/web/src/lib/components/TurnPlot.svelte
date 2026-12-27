<script lang="ts">
	import type { TurnRow } from '../types';
	import { signed } from '../format';
	import { english, t, words } from '#lib/i18n.ts';
	import Tooltip from './Tooltip.svelte';

	// Players who took up the comp at each landmark turn: their mean place against everyone alive at
	// that turn (left of 0 is better), with a 95% interval. Rows without players stay empty.
	let { rows }: { rows: TurnRow[] } = $props();

	let width = $state(0);
	let hover = $state<number | null>(null);
	const LW = 52;
	const NW = english ? 66 : 46; // "14 players"
	const RH = 30;
	const D = 3;
	const H = $derived(rows.length * RH + 26);
	const x = (v: number) => LW + ((Math.max(-D, Math.min(D, v)) + D) / (2 * D)) * (width - LW - NW);
	const tone = (m: number) =>
		m <= -0.2 ? 'var(--color-t0)' : m >= 0.2 ? 'var(--color-t4)' : 'var(--color-t2)';
</script>

<div class="tp" bind:clientWidth={width}>
	{#if width}
		<svg {width} height={H} role="img" aria-label={t('各回合走上这个流派的人，比同回合在走攻略的人好多少名')}>
			{#each [-2, -1, 0, 1, 2] as v (v)}
				<line
					x1={x(v)}
					x2={x(v)}
					y1="0"
					y2={rows.length * RH}
					stroke={v === 0 ? 'var(--color-faint)' : 'var(--color-grid)'}
					stroke-width={v === 0 ? 1.5 : 1}
					stroke-dasharray={v === 0 ? '6 4' : undefined}
				/>
			{/each}
			{#each rows as r, i (r.turn)}
				{@const cy = i * RH + RH / 2}
				<g
					role="button"
					tabindex="0"
					aria-label="{t('第 {turn} 回合 {n} 人', { turn: r.turn, n: r.games })} {r.mean == null
						? ''
						: t('{delta} 名', { delta: signed(r.mean) })}"
					onpointerenter={() => (hover = i)}
					onpointerleave={() => (hover = null)}
					onfocus={() => (hover = i)}
					onblur={() => (hover = null)}
				>
					<rect
						x="0"
						y={i * RH}
						{width}
						height={RH}
						fill={hover === i ? 'rgb(255 255 255 / 0.03)' : 'transparent'}
					/>
					<text x="0" y={cy + 4} class="lab">{t('{turn} 回合', { turn: r.turn })}</text>
					{#if r.mean != null}
						<line
							x1={x(r.interval[0])}
							x2={x(r.interval[1])}
							y1={cy}
							y2={cy}
							stroke={tone(r.mean)}
							stroke-opacity="0.45"
							stroke-width="2"
							stroke-linecap="round"
						/>
						<circle
							cx={x(r.mean)}
							{cy}
							r="5"
							fill={tone(r.mean)}
							stroke="var(--color-panel)"
							stroke-width="2"
						/>
					{/if}
					<text x={width} y={cy + 4} text-anchor="end" class="n" class:zero={!r.games}>
						{r.games}
						{t('人', { n: r.games })}
					</text>
				</g>
			{/each}
			{#each [-2, 0, 2] as v (v)}
				<text x={x(v)} y={rows.length * RH + 16} text-anchor="middle" class="tick">{signed(v, 0)}</text>
			{/each}
			<text x={english ? 0 : LW} y={rows.length * RH + 16} class="tick end">{t('更好')}</text>
			<text x={english ? width : width - NW} y={rows.length * RH + 16} text-anchor="end" class="tick end">
				{t('更差')}
			</text>
		</svg>
		{#if hover !== null}
			{@const r = rows[hover]}
			{#if r.mean != null}
				{@const [before, after] = words(
					t('第 {turn} 回合 {n} 人 {x} 名 区间 {a} 到 {b}', {
						turn: r.turn,
						n: r.games,
						a: signed(r.interval[0], 1),
						b: signed(r.interval[1], 1)
					})
				)}
				<Tooltip x={x(r.mean)} y={hover * RH + 4} {width}>
					{before}<b>{signed(r.mean)}</b>{after}
				</Tooltip>
			{/if}
		{/if}
	{/if}
</div>

<style>
	.tp {
		position: relative;
		width: 100%;
		min-height: 140px;
	}
	svg {
		display: block;
		overflow: visible;
	}
	g[role='button'] {
		outline: none;
	}
	g[role='button']:focus-visible rect {
		stroke: var(--color-gold);
	}
	.lab {
		fill: var(--color-dim);
		font-size: 12.5px;
	}
	.n {
		fill: var(--color-dim);
		font-size: 12.5px;
		font-variant-numeric: tabular-nums;
	}
	.n.zero {
		fill: var(--color-faint);
	}
	.tick {
		fill: var(--color-faint);
		font-size: 11.5px;
		font-variant-numeric: tabular-nums;
	}
	.end {
		font-size: 11px;
	}
</style>
