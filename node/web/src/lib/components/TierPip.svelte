<script lang="ts">
	import { t } from '#lib/i18n.ts';

	// A tavern tier, drawn like a small shield with its number (0: not in the shop pool).
	let { tier, size = 18 }: { tier: number; size?: number } = $props();
	const label = $derived(tier ? t('{tier} 级', { tier }) : t('不在卡池'));
</script>

<span
	class="pip"
	style:width="{size}px"
	style:height="{size}px"
	style:font-size="{Math.round(size * 0.62)}px"
	title={label}
	aria-label={label}
>
	{tier || '·'}
</span>

<style>
	.pip {
		display: inline-grid;
		place-items: center;
		flex: none;
		border-radius: 30% 30% 45% 45%;
		background: radial-gradient(circle at 50% 30%, #4a3a1e, #241b0e 75%);
		border: 1px solid #8a6a30;
		color: #f3cd7a;
		font-weight: 700;
		line-height: 1;
		font-variant-numeric: tabular-nums;
		box-shadow: inset 0 1px 0 rgb(255 220 150 / 0.15);
	}
</style>
