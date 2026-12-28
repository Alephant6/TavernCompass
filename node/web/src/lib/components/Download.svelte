<script lang="ts">
	// Get the overlay for the visitor's system (with `other`, a link for the other one too): from this
	// site's mirror when it has the newest release (GitHub is slow from some networks), else from
	// GitHub's release page.
	import { t } from '#lib/i18n.ts';
	import { MAC, RELEASES } from '#lib/links.ts';
	import type { Release, Zip } from '#lib/types.ts';

	let {
		release,
		gold = false,
		version = true,
		other = false
	}: { release: Release | null; gold?: boolean; version?: boolean; other?: boolean } = $props();
	const label = t('下载浮窗');
	const link = (z: Zip) => ({
		href: `/release/${encodeURIComponent(z.file)}`,
		download: z.file,
		'data-sveltekit-reload': true,
		title: `${z.file}  ${(z.size / 1048576).toFixed(1)} MB`
	});
</script>

{#if release}
	<a class="btn" class:btn-gold={gold} {...link(MAC ? release.mac : release.windows)}>
		{label}{#if version}<span class="v">v{release.version}</span>{/if}
	</a>
	{#if other}
		<a class="link" {...link(MAC ? release.windows : release.mac)}>
			{MAC ? t('Windows 版') : t('Mac 版')}
		</a>
	{/if}
{:else}
	<a class="btn" class:btn-gold={gold} href={RELEASES}>{label}</a>
{/if}

<style>
	.v {
		font-weight: 500;
		opacity: 0.75;
		font-variant-numeric: tabular-nums;
	}
</style>
