<script lang="ts">
	import { t } from '#lib/i18n.ts';

	import { NEED } from '../format';

	// How far the games go towards a tier; two weeks ago's count half.
	let { n }: { n: number } = $props();
	const shown = $derived(Math.floor(n));
</script>

<div class="sm">
	<div class="row">
		<span>{t('离评级还差')}</span>
		<span class="v"><b>{NEED - shown}</b> <span class="of">{t('局', { n: NEED - shown })}</span></span>
	</div>
	<div
		class="track"
		role="meter"
		aria-valuemin="0"
		aria-valuemax={NEED}
		aria-valuenow={shown}
		aria-label={t('离评级还差')}
	>
		<div class="bar" style:width="{(shown / NEED) * 100}%"></div>
	</div>
</div>

<style>
	.sm {
		font-size: 12.5px;
		color: var(--color-dim);
	}
	.row {
		display: flex;
		justify-content: space-between;
		align-items: baseline;
	}
	.v {
		font-variant-numeric: tabular-nums;
	}
	.of {
		margin-left: 0.3em;
	}
	.v b {
		color: var(--color-ink);
		font-size: 14px;
	}
	.track {
		position: relative;
		height: 6px;
		margin-top: 0.3rem;
		border-radius: 999px;
		background: rgb(200 146 47 / 0.18);
	}
	.bar {
		height: 100%;
		border-radius: 999px;
		background: var(--color-series);
		min-width: 3px;
	}
</style>
