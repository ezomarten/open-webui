<script lang="ts">
	import { flyAndScale } from '$lib/utils/transitions';
	import { tick } from 'svelte';

	/** Whether the dropdown is open */
	export let show = false;

	/** Side to open on: 'bottom' | 'top' */
	export let side = 'bottom';

	/** Alignment: 'start' | 'end' */
	export let align = 'start';

	/** Optional positioning anchor within a larger clickable trigger. */
	export let anchorElement: HTMLElement | null = null;

	/** Close when clicking outside */
	export let closeOnOutsideClick = true;

	/** Close action menus after selection. Submenu triggers prevent the default click. */
	export let closeOnSelect = false;

	/** Called when open/close state changes */
	export let onOpenChange: (state: boolean) => void = () => {};

	/** CSS classes for the dropdown content container */
	export let contentClass = '';

	const DEFAULT_MAX_HEIGHT = 'min(32rem, calc(100dvh - 2rem))';

	/** Max height for the dropdown content; undefined uses the default */
	export let maxHeight: string | undefined = undefined;
	$: effectiveMaxHeight = maxHeight ?? DEFAULT_MAX_HEIGHT;

	/** Side offset in px */
	export let sideOffset = 4;

	let triggerEl: HTMLElement;
	let triggerControl: HTMLElement | null = null; // fork keeps upstream's trigger-control a11y pattern
	let contentEl: HTMLDivElement;

	function isTargetWithinNestedSubmenuTree(target: EventTarget | null) {
		const element = target instanceof Element ? target : null;

		if (!element || !contentEl) {
			return false;
		}

		const targetChain = element
			.closest('[data-dropdown-sub-chain]')
			?.getAttribute('data-dropdown-sub-chain');

		if (!targetChain) {
			return false;
		}

		return targetChain.split(',').some((submenuId) => {
			return !!contentEl.querySelector(`[data-dropdown-sub-trigger-id="${submenuId}"]`);
		});
	}

	/** Svelte action: moves the node to document.body */
	function portal(node: HTMLElement) {
		document.body.appendChild(node);
		return {
			destroy() {
				if (node.parentNode) {
					node.parentNode.removeChild(node);
				}
			}
		};
	}

	/** Svelte action: captures the first child element as the trigger reference */
	function trigger(node: HTMLElement, expanded: boolean) {
		triggerEl = (node.firstElementChild as HTMLElement | null) || node;
		triggerControl = node.querySelector<HTMLElement>(
			'button, a[href], [tabindex]:not([tabindex="-1"])'
		);
		triggerControl?.setAttribute('aria-haspopup', 'true');
		triggerControl?.setAttribute('aria-expanded', String(expanded));
		function handleClick(e: MouseEvent) {
			e.preventDefault();
			toggleOpen();
		}
		function handleKeydown(e) {
			if (e.key === 'Enter' || e.key === ' ') {
				e.preventDefault();
				if (show) closeDropdown();
				else openDropdown(true);
			}
		}
		node.addEventListener('click', handleClick);
		node.addEventListener('keydown', handleKeydown);
		return {
			update(expanded: boolean) {
				triggerControl?.setAttribute('aria-expanded', String(expanded));
			},
			destroy() {
				node.removeEventListener('click', handleClick);
				node.removeEventListener('keydown', handleKeydown);
			}
		};
	}

	function positionContent() {
		if (!triggerEl || !contentEl) return;
		const rect = (anchorElement ?? triggerEl).getBoundingClientRect();

		contentEl.style.position = 'fixed';
		contentEl.style.zIndex = '9999';

		const contentHeight = contentEl.offsetHeight || 0;
		const spaceBelow = window.innerHeight - rect.bottom - sideOffset;
		const spaceAbove = rect.top - sideOffset;

		// Auto-flip: prefer the requested side, but flip if not enough space
		let openAbove = side === 'top';
		if (side === 'bottom' && spaceBelow < contentHeight && spaceAbove > spaceBelow) {
			openAbove = true;
		} else if (side === 'top' && spaceAbove < contentHeight && spaceBelow > spaceAbove) {
			openAbove = false;
		}

		if (openAbove) {
			contentEl.style.bottom = `${window.innerHeight - rect.top + sideOffset}px`;
			contentEl.style.top = 'auto';
		} else {
			contentEl.style.top = `${rect.bottom + sideOffset}px`;
			contentEl.style.bottom = 'auto';
		}

		if (align === 'end') {
			let right = window.innerWidth - rect.right;
			// Shift if overflowing left edge
			const contentWidth = contentEl.offsetWidth || 0;
			if (right + contentWidth > window.innerWidth) {
				right = window.innerWidth - contentWidth - 16;
			}
			contentEl.style.right = `${Math.max(16, right)}px`;
			contentEl.style.left = 'auto';
		} else {
			let left = rect.left;
			// Shift if overflowing right edge
			const contentWidth = contentEl.offsetWidth || 0;
			if (left + contentWidth + 16 > window.innerWidth) {
				left = window.innerWidth - contentWidth - 16;
			}
			contentEl.style.left = `${Math.max(16, left)}px`;
			contentEl.style.right = 'auto';
		}
	}

	async function toggleOpen() {
		show = !show;
		onOpenChange(show);
		if (show) {
			await tick();
			positionContent();
			// Re-check after transition renders real dimensions
			setTimeout(positionContent, 50);
		}
	}

	// Fork keeps upstream's keyboard-open entry point for the handleKeydown path.
	function openDropdown(focusContent = false) {
		if (show) return;
		show = true;
		onOpenChange(true);
	}

	// React to external show changes (e.g. bind:show toggled by parent component)
	$: if (show) {
		tick().then(() => {
			positionContent();
			setTimeout(positionContent, 50);
		});
	}

	function closeDropdown() {
		show = false;
		onOpenChange(false);
	}

	function handleWindowPointerDown(event: PointerEvent) {
		const targetNode = event.target instanceof Node ? event.target : null;

		if (!show || !closeOnOutsideClick) return;
		if (triggerEl?.contains(targetNode)) return;
		if (contentEl?.contains(targetNode)) return;
		if (isTargetWithinNestedSubmenuTree(event.target)) return;
		// Submenus and listboxes can be portaled outside contentEl.
		if (event.target instanceof Element && event.target.closest('[role="menu"], [role="listbox"]'))
			return;
		show = false;
		onOpenChange(false);
	}

	function handleKeydown(event: KeyboardEvent) {
		if (event.key === 'Escape' && show) {
			show = false;
			onOpenChange(false);
		}

		if (
			['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(event.key) &&
			event.target instanceof HTMLElement &&
			event.target.matches('[role^="menuitem"]') &&
			contentEl?.contains(event.target)
		) {
			const items = [
				...contentEl.querySelectorAll<HTMLElement>('[role^="menuitem"]:not([disabled])')
			].filter((item) => item.getClientRects().length > 0);
			const index = items.indexOf(event.target);
			const nextIndex =
				event.key === 'Home'
					? 0
					: event.key === 'End'
						? items.length - 1
						: (index + (event.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length;

			event.preventDefault();
			items[nextIndex]?.focus();
		}
	}

	/** Close the dropdown programmatically */
	export function close() {
		show = false;
		onOpenChange(false);
	}

	import { onMount, onDestroy } from 'svelte';

	let onPointerDown: ((event: PointerEvent) => void) | null = null;
	onMount(() => {
		onPointerDown = (e: PointerEvent) => handleWindowPointerDown(e);
		document.addEventListener('pointerdown', onPointerDown, true);
	});
	onDestroy(() => {
		if (onPointerDown) {
			document.removeEventListener('pointerdown', onPointerDown, true);
		}
	});
</script>

<svelte:window
	on:keydown={handleKeydown}
	on:scroll|capture={positionContent}
	on:resize={positionContent}
/>

<span
	use:trigger={show}
	style="display: contents; cursor: pointer;"
	role={triggerControl ? undefined : 'button'}
	aria-haspopup={triggerControl ? undefined : 'true'}
	aria-expanded={triggerControl ? undefined : show}
>
	<slot />
</span>

{#if show}
	<!-- svelte-ignore a11y-click-events-have-key-events -->
	<!-- svelte-ignore a11y-no-static-element-interactions -->
	<div
		use:portal
		bind:this={contentEl}
		class="no-drag-region {contentClass}"
		role="menu"
		style:max-height={maxHeight}
		style:overflow-y="auto"
		transition:flyAndScale
		on:click={(e) => {
			e.stopPropagation();
			if (closeOnSelect && !e.defaultPrevented) closeDropdown();
		}}
		on:pointerdown={(e) => e.stopPropagation()}
		on:keydown={handleKeydown}
	>
		<slot name="content" />
	</div>
{/if}
