/* Search, filters, "show more", light and dark. The cards are in the page already (build.py), so everything still works as plain links without this file. */
(function () {
	"use strict";

	var FIRST = 12, STEP = 24;                      // cards at first (home page without filters) and with every step
	var $ = function (id) { return document.getElementById(id); };
	var grid = $("grid"), input = $("q");
	var toolLinks = [].slice.call(document.querySelectorAll("#by-tool a"));
	var topicButtons = [].slice.call(document.querySelectorAll("#by-topic button"));
	var norm = function (s) { return s.toLowerCase().replace(/ł/g, "l").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ").trim(); };

	/* ---- a card with a later date (data-from, see build.py) waits outside the page until its day comes */
	var now = new Date(), today = [now.getFullYear(), ("0" + (now.getMonth() + 1)).slice(-2), ("0" + now.getDate()).slice(-2)].join("-");
	[].slice.call(grid.querySelectorAll("[data-from]")).forEach(function (el) { if (el.dataset.from > today) el.remove(); });
	input.placeholder = input.placeholder.replace(/\d+/, grid.children.length);

	var cards = [].map.call(grid.children, function (el, home) {
		var topics = el.dataset.topics.split("|"), source = el.querySelector(".source");
		return {
			el: el, tool: el.dataset.tool, topics: topics, order: +el.dataset.order, pick: "pick" in el.dataset,
			words: " " + norm([el.querySelector("h3").textContent, el.querySelector(".text").textContent, el.dataset.tool, topics.join(" "), el.dataset.words, source ? source.href : ""].join(" "))
		};
	});
	var byDate = cards.slice().sort(function (a, b) { return a.order - b.order; });
	var homeOrder = byDate.filter(function (c) { return c.pick; }).concat(byDate.filter(function (c) { return !c.pick; }));

	var state = { tool: "", topic: "", q: "" }, limit = FIRST, lastOrder = null;

	/* ---- address: the tool is the page, the topic and the search are parameters */
	function read() {
		var file = location.pathname.split("/").pop(), link = toolLinks.filter(function (a) { return file && a.getAttribute("href") === file; })[0];
		var p = new URLSearchParams(location.search), key = p.get("topic");
		var topic = topicButtons.filter(function (b) { return b.dataset.key === key; })[0];
		state = { tool: link ? link.dataset.tool : "", topic: topic ? topic.dataset.topic : "", q: p.get("q") || "" };
		input.value = state.q;
	}
	function write(replace) {
		var link = toolLinks.filter(function (a) { return a.dataset.tool === state.tool; })[0], p = new URLSearchParams();
		var topic = topicButtons.filter(function (b) { return b.dataset.topic === state.topic; })[0];
		if (topic) p.set("topic", topic.dataset.key);
		if (state.q.trim()) p.set("q", state.q.trim());
		var url = link.getAttribute("href") + (p.toString() ? "?" + p : "");
		try { history[replace ? "replaceState" : "pushState"](null, "", url); } catch (e) { /* opened from disk */ }
	}

	/* ---- filtering */
	function hits(c, skip) {
		return (skip === "tool" || !state.tool || c.tool === state.tool) &&
			(skip === "topic" || !state.topic || c.topics.indexOf(state.topic) > -1) &&
			norm(state.q).split(" ").every(function (w) { return c.words.indexOf(" " + w) > -1; });      // every word, from its beginning
	}
	function plural(n) { return n + (n === 1 ? " project" : " projects"); }

	function render() {
		var filtered = !!(state.tool || state.topic || state.q.trim()), order = filtered ? byDate : homeOrder;
		if (order !== lastOrder) {
			order.forEach(function (c) { grid.appendChild(c.el); });
			lastOrder = order;
		}
		var found = order.filter(function (c) { return hits(c); }), shown = Math.min(found.length, limit);
		cards.forEach(function (c) { c.el.hidden = true; });
		found.slice(0, shown).forEach(function (c) { c.el.hidden = false; });
		document.body.classList.toggle("is-home", !filtered);

		toolLinks.forEach(function (a) {
			var n = cards.filter(function (c) { return hits(c, "tool") && (!a.dataset.tool || c.tool === a.dataset.tool); }).length;
			a.querySelector(".n").textContent = n;
			if (a.dataset.tool === state.tool) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
		});
		topicButtons.forEach(function (b) {
			var on = b.dataset.topic === state.topic;
			var n = cards.filter(function (c) { return hits(c, "topic") && c.topics.indexOf(b.dataset.topic) > -1; }).length;
			b.querySelector(".n").textContent = n;
			b.setAttribute("aria-pressed", on);
			b.disabled = !n && !on;
		});

		$("heading").textContent = state.tool ? state.tool + " projects" : "All projects";
		document.title = state.tool ? state.tool + " projects | Kamil Molasy" : "Kamil Molasy | Data portfolio";
		var what = plural(found.length) + (state.topic ? " in " + state.topic : "") + (state.q.trim() ? " for \u201c" + state.q.trim() + "\u201d" : "");
		$("status").textContent = shown < found.length ? "Showing " + shown + " of " + what : what;
		$("reset").hidden = !(state.topic || state.q.trim());
		$("clear").hidden = !input.value;
		$("none").hidden = found.length > 0;
		$("more").hidden = shown >= found.length;
		$("more-btn").textContent = "Show " + Math.min(STEP, found.length - shown) + " more";
		grid.classList.add("ready");
		fold();
		return found;
	}
	function change(next, replace) {
		for (var k in next) state[k] = next[k];
		limit = state.tool || state.topic || state.q.trim() ? STEP : FIRST;
		write(replace);
		render();
		var top = document.getElementById("projects").getBoundingClientRect().top;
		if (top < -200) $("projects").scrollIntoView();
	}

	/* ---- long descriptions: four lines and a "More" button, only where something is cut */
	function fold() {
		cards.forEach(function (c) {
			if (c.el.hidden || c.open) return;
			var t = c.el.querySelector(".text");
			t.classList.add("cut");
			var over = t.scrollHeight > t.clientHeight + 2;
			if (over && !c.button) {
				c.button = document.createElement("button");
				c.button.type = "button";
				c.button.className = "link unfold";
				c.button.innerHTML = '<span></span><span class="vh"></span>';
				c.button.lastChild.textContent = " about " + c.el.querySelector("h3 a").firstChild.textContent;
				c.button.addEventListener("click", function () { c.open = !c.open; t.classList.toggle("cut", !c.open); label(c); });
				t.after(c.button);
				label(c);
			}
			if (c.button) c.button.hidden = !over;
		});
	}
	function label(c) {
		c.button.firstChild.textContent = c.open ? "Less" : "More";
		c.button.setAttribute("aria-expanded", !!c.open);
	}

	/* ---- events */
	$("by-tool").addEventListener("click", function (ev) {
		var a = ev.target.closest("a");
		if (!a || ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.button) return;
		ev.preventDefault();
		var topicStays = cards.some(function (c) { return (!a.dataset.tool || c.tool === a.dataset.tool) && c.topics.indexOf(state.topic) > -1; });
		change({ tool: a.dataset.tool, topic: topicStays ? state.topic : "" });
	});
	$("by-topic").addEventListener("click", function (ev) {
		var b = ev.target.closest("button");
		if (b) change({ topic: b.dataset.topic === state.topic ? "" : b.dataset.topic });
	});
	input.addEventListener("input", function () { change({ q: input.value }, true); });
	$("clear").addEventListener("click", function () { input.value = ""; change({ q: "" }, true); input.focus(); });
	$("reset").addEventListener("click", function () { input.value = ""; change({ topic: "", q: "" }); input.focus({ preventScroll: true }); });
	$("reset2").addEventListener("click", function () { input.value = ""; change({ tool: "", topic: "", q: "" }); $("projects").focus(); });
	$("more-btn").addEventListener("click", function () {
		var before = limit;
		limit += STEP;
		var next = render()[before];
		if (next) next.el.querySelector("h3 a").focus({ preventScroll: true });
	});
	document.addEventListener("keydown", function (ev) {
		if (ev.key === "/" && !/^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName) && !ev.ctrlKey && !ev.metaKey) { ev.preventDefault(); input.focus(); }
		if (ev.key === "Escape" && document.activeElement === input && input.value) { input.value = ""; change({ q: "" }, true); }
	});
	addEventListener("popstate", function () { read(); limit = state.tool || state.topic || state.q ? STEP : FIRST; render(); });
	var wait;
	addEventListener("resize", function () { clearTimeout(wait); wait = setTimeout(fold, 150); });

	$("theme").addEventListener("click", function () {
		var root = document.documentElement, dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
		root.dataset.theme = dark ? "light" : "dark";
		try { localStorage.setItem("theme", root.dataset.theme); } catch (e) { /* private window */ }
	});
	[].forEach.call(document.querySelectorAll("[data-copy]"), function (b) {
		var said = function (text) { b.textContent = text; setTimeout(function () { b.textContent = "Copy address"; }, 2500); };
		var older = function () {                      // where the clipboard is blocked: select the address and copy the selection
			getSelection().selectAllChildren(b.closest(".ways, #contact").querySelector(".addr"));
			var ok = false;
			try { ok = document.execCommand("copy"); } catch (e) { /* not supported */ }
			said(ok ? "Copied" : "Selected, press Ctrl+C");
		};
		b.addEventListener("click", function () {
			if (navigator.clipboard) navigator.clipboard.writeText(b.dataset.copy).then(function () { said("Copied"); }, older); else older();
		});
	});
	var emailMenu = $("write");                       // the "Email me" menu closes with Escape and with a click next to it
	document.addEventListener("click", function (ev) { if (!emailMenu.contains(ev.target)) emailMenu.open = false; });
	document.addEventListener("keydown", function (ev) {
		if (ev.key === "Escape" && emailMenu.open) { emailMenu.open = false; emailMenu.querySelector("summary").focus(); }
	});
	if ("IntersectionObserver" in window) {
		var past = false, end = false, foot = document.querySelector(".foot");      // the button must not cover the links in the footer
		var watch = new IntersectionObserver(function (en) {
			en.forEach(function (x) {
				if (x.target === foot) end = x.isIntersecting; else past = !x.isIntersecting && x.boundingClientRect.top < 0;
			});
			$("totop").hidden = !past || end;
		});
		watch.observe($("tools"));
		watch.observe(foot);
	}

	read();
	limit = state.tool || state.topic || state.q ? STEP : FIRST;
	render();
	if (document.fonts && document.fonts.ready) document.fonts.ready.then(fold);
})();
