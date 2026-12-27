// What the service worker says of the answers this page was opened with: one has changed, or the node has a newer app.
import { browser, version } from '$app/env';
import { invalidateAll } from '$app/navigation';

let mounted = false;
let timer: ReturnType<typeof setTimeout> | undefined;
let changed = false;

/** Loads the page's data again, in place; several answers that changed together, once. */
function renew(): void {
	clearTimeout(timer);
	timer = setTimeout(() => {
		changed = false;
		void invalidateAll();
	}, 50);
}

function hear({ data }: MessageEvent): void {
	if (data === 'changed') {
		changed = true;
		if (mounted) renew();
	} else if (data?.version && data.version !== version) {
		try {
			if (sessionStorage.getItem('app') === data.version) return; // once: a cache may still hold the old shell
			sessionStorage.setItem('app', data.version);
		} catch {
			return;
		}
		location.reload();
	}
}

if (browser) navigator.serviceWorker?.addEventListener('message', hear);

/** The page is up: from here on it can be loaded again. */
export function mountedNow(): void {
	mounted = true;
	if (changed) renew();
}
