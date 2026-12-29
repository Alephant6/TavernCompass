<script lang="ts">
	import { NEED } from '../format';
	import { t } from '#lib/i18n.ts';

	// The learned tier of a guide, or how far the games go towards one (SampleMeter's NEED); the author's own beside it until then.
	let {
		tier,
		n,
		author = '',
		large = false
	}: { tier: string | null; n: number; author?: string; large?: boolean } = $props();
</script>

<span class="wrap">
	{#if tier}
		<span class="rb" class:large style:--c="var(--color-{tier.toLowerCase()})">
			<i aria-hidden="true"></i>{tier}
		</span>
	{:else}
		<span class="rb thin" class:large title={t('满 {n} 局给评级', { n: NEED })}>
			{Math.floor(n)}/{NEED}
			{t('局', { n: NEED })}
		</span>
		{#if author && !large}<span class="author">{t('作者评 {tier}', { tier: author })}</span>{/if}
	{/if}
</span>

<style>
	.wrap {
		display: inline-flex;
		align-items: center;
		gap: 0.5rem;
		flex-wrap: wrap;
		justify-content: flex-end;
	}
	.rb {
		display: inline-flex;
		align-items: center;
		gap: 0.35rem;
		padding: 0.05rem 0.55rem;
		border-radius: 999px;
		border: 1px solid color-mix(in oklab, var(--c) 55%, transparent);
		background: color-mix(in oklab, var(--c) 14%, transparent);
		color: var(--color-ink);
		font-weight: 700;
		font-size: 13px;
		white-space: nowrap;
		font-variant-numeric: tabular-nums;
	}
	.rb i {
		width: 8px;
		height: 8px;
		border-radius: 50%;
		background: var(--c);
		box-shadow: 0 0 0 2px var(--color-panel);
	}
	.large {
		font-size: 17px;
		padding: 0.15rem 0.8rem;
	}
	.large i {
		width: 10px;
		height: 10px;
	}
	.thin {
		border: 1px dashed var(--color-axis);
		background: transparent;
		color: var(--color-dim);
		font-weight: 500;
	}
	.author {
		font-size: 12.5px;
		color: var(--color-faint);
		white-space: nowrap;
	}
</style>
