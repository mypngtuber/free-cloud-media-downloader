(() => {
  "use strict";

  const cfg = window.APP_CONFIG || {};
  const API_BASE = String(cfg.apiBase || "").replace(/\/+$/, "");
  const API_KEY = cfg.clientKey || "public-demo-key";
  const BACKEND_MISSING = !API_BASE && /\.github\.io$/i.test(location.hostname);
  const $ = (selector) => document.querySelector(selector);

  const I18N = {
    en: {
      appName: "Free Cloud Media Downloader",
      tagline: "Zero-cost · cloud worker · authorized media",
      heroTitle: "Download public media from the cloud.",
      heroSubtitle: "Paste an authorized public link. A free cloud worker downloads it, then gives you a temporary link. No local processing, no paid services.",
      heroNote: "The download runs on a free cloud server, not on your computer or internet connection.",
      backendMissing: "The free backend is not deployed yet. The frontend and API code are ready; follow docs/DEPLOYMENT.md and set API_BASE_URL. Downloads will fail until then.",
      downloadForm: "Download form",
      urlLabel: "Media URL",
      urlPlaceholder: "https://www.youtube.com/watch?v=…",
      urlHelp: "Authorized sources only: YouTube, Archive.org, Blender, Wikimedia, Vimeo, SoundCloud, Dailymotion and direct media links on those hosts.",
      qualityLabel: "Quality",
      qualityBest: "Best available",
      quality1080p: "1080p",
      quality720p: "720p",
      quality480p: "480p",
      quality360p: "360p",
      qualityAudio: "Audio only (M4A)",
      preview: "Preview",
      previewing: "Loading…",
      download: "Download media",
      previewTitle: "Media preview",
      duration: "Duration",
      source: "Source",
      availableQualities: "Available qualities",
      availableFormats: "Available formats",
      format: "Format",
      type: "Type",
      size: "Size",
      video: "Video",
      audio: "Audio",
      jobTitle: "Download job",
      jobMediaTitle: "Media",
      downloadFile: "Download file",
      newJob: "Start another",
      recentJobs: "Recent jobs",
      noRecent: "No jobs yet in this browser.",
      clear: "Clear",
      view: "View",
      delete: "Delete",
      freeTitle: "Why is it free?",
      freeBody: "Frontend on GitHub Pages, API on a free web-service tier, and no paid storage or database. Temporary files are deleted automatically.",
      limitsTitle: "Honest limits",
      limitsBody: "Free servers are small and may sleep. YouTube can reject data-center IPs; when that happens the app reports YOUTUBE_ACCESS_BLOCKED instead of pretending to succeed.",
      footerNote: "For publicly accessible and legally authorized media only. Respect copyright and each platform's terms.",
      apiDocs: "API docs",
      platformYouTube: "YouTube",
      platformArchive: "Archive.org",
      platformBlender: "Blender",
      platformWikimedia: "Wikimedia",
      platformVimeo: "Vimeo",
      platformSoundCloud: "SoundCloud",
      platformDailymotion: "Dailymotion",
      platformUnknown: "Unknown host — may be rejected",
      queuedMsg: "Job queued. A free worker will pick it up shortly.",
      processingMsg: "Reading media metadata…",
      downloadingMsg: "Downloading media…",
      mergingMsg: "Merging video and audio…",
      uploadingMsg: "Preparing the file…",
      completedMsg: "Download complete. The link expires automatically.",
      failedMsg: "The job failed.",
      expiredMsg: "This temporary file has expired.",
      statusQueued: "Queued",
      statusProcessing: "Processing",
      statusDownloading: "Downloading",
      statusMerging: "Merging",
      statusUploading: "Preparing",
      statusCompleted: "Completed",
      statusFailed: "Failed",
      statusExpired: "Expired",
      progressText: "{percent}% · {speed} · ETA {eta}",
      expiresIn: "Link expires in {time}.",
      previewFailed: "Could not load the preview.",
      errorGeneric: "Something went wrong. Please try again.",
      errorNetwork: "Cannot reach the backend. It may be asleep or not deployed yet.",
      errorUnauthorized: "API key rejected. Check frontend/config.js.",
      errYOUTUBE_ACCESS_BLOCKED: "YouTube rejected this server's IP address (bot verification). This is a source restriction; try another authorized source.",
      errHOST_NOT_ALLOWED: "This host is not on the authorized media allowlist.",
      errINVALID_URL: "Enter a valid public http(s) media URL.",
      errPRIVATE_ADDRESS_BLOCKED: "That URL points to a private or internal address.",
      errRATE_LIMITED: "Too many requests. Wait a moment and try again.",
      errFILE_TOO_LARGE: "The media is larger than this free server allows.",
      errDURATION_TOO_LONG: "The media is longer than this free server allows.",
      errMEDIA_UNAVAILABLE: "The media is unavailable, private, or region-locked.",
      errFORMAT_UNAVAILABLE: "That quality is not available for this media.",
      errTIMEOUT: "The download timed out. Try a smaller quality.",
      errSTORAGE_FULL: "Temporary storage is full. Try again later.",
      errJOB_NOT_FOUND: "That job no longer exists.",
      errEXPIRED: "The temporary file has expired.",
      errJOB_ACTIVE: "The job is still running. Wait for it to finish.",
      errLIVE_NOT_SUPPORTED: "Live streams are not supported.",
      unknown: "Unknown",
    },
    ar: {
      appName: "مُحمّل الوسائط السحابي المجاني",
      tagline: "بدون تكلفة · عامل سحابي · وسائط مصرّح بها",
      heroTitle: "حمّل الوسائط العامة من السحابة.",
      heroSubtitle: "الصق رابطاً عاماً مصرّحاً به. يقوم عامل سحابي مجاني بتحميله ثم يمنحك رابطاً مؤقتاً. لا معالجة على جهازك ولا خدمات مدفوعة.",
      heroNote: "يتم التحميل على خادم سحابي مجاني، وليس على حاسوبك أو اتصالك بالإنترنت.",
      backendMissing: "لم يُنشر الخادم المجاني بعد. الواجهة وكود API جاهزان؛ راجع docs/DEPLOYMENT.md واضبط API_BASE_URL. سيفشل التحميل حتى ذلك الحين.",
      downloadForm: "نموذج التحميل",
      urlLabel: "رابط الوسائط",
      urlPlaceholder: "https://www.youtube.com/watch?v=…",
      urlHelp: "المصادر المصرّح بها فقط: يوتيوب، أرشيف الإنترنت، بليندر، ويكيميديا، فيميو، ساوندكلاود، ديلي موشن، والروابط المباشرة على هذه المضيفات.",
      qualityLabel: "الجودة",
      qualityBest: "أفضل جودة متاحة",
      quality1080p: "1080p",
      quality720p: "720p",
      quality480p: "480p",
      quality360p: "360p",
      qualityAudio: "صوت فقط (M4A)",
      preview: "معاينة",
      previewing: "جارٍ التحميل…",
      download: "تحميل الوسائط",
      previewTitle: "معاينة الوسائط",
      duration: "المدة",
      source: "المصدر",
      availableQualities: "الجودات المتاحة",
      availableFormats: "الصيغ المتاحة",
      format: "الصيغة",
      type: "النوع",
      size: "الحجم",
      video: "فيديو",
      audio: "صوت",
      jobTitle: "مهمة التحميل",
      jobMediaTitle: "الوسائط",
      downloadFile: "تحميل الملف",
      newJob: "مهمة أخرى",
      recentJobs: "المهام الأخيرة",
      noRecent: "لا توجد مهام بعد في هذا المتصفح.",
      clear: "مسح",
      view: "عرض",
      delete: "حذف",
      freeTitle: "لماذا هو مجاني؟",
      freeBody: "الواجهة على GitHub Pages، والواجهة البرمجية على طبقة استضافة مجانية، بدون تخزين أو قاعدة بيانات مدفوعة. تُحذف الملفات المؤقتة تلقائياً.",
      limitsTitle: "حدود صريحة",
      limitsBody: "الخوادم المجانية صغيرة وقد تنام. قد يرفض يوتيوب عناوين IP الخاصة بمراكز البيانات؛ عندها يعرض التطبيق YOUTUBE_ACCESS_BLOCKED بدلاً من ادعاء النجاح.",
      footerNote: "للوسائط العامة والمصرّح بها قانونياً فقط. احترم حقوق النشر وشروط كل منصة.",
      apiDocs: "توثيق API",
      platformYouTube: "يوتيوب",
      platformArchive: "أرشيف الإنترنت",
      platformBlender: "بليندر",
      platformWikimedia: "ويكيميديا",
      platformVimeo: "فيميو",
      platformSoundCloud: "ساوندكلاود",
      platformDailymotion: "ديلي موشن",
      platformUnknown: "مضيف غير معروف — قد يُرفض",
      queuedMsg: "المهمة في الانتظار. سيبدأ عامل مجاني قريباً.",
      processingMsg: "جارٍ قراءة بيانات الوسائط…",
      downloadingMsg: "جارٍ تحميل الوسائط…",
      mergingMsg: "جارٍ دمج الفيديو والصوت…",
      uploadingMsg: "جارٍ تجهيز الملف…",
      completedMsg: "اكتمل التحميل. سينتهي صلاحية الرابط تلقائياً.",
      failedMsg: "فشلت المهمة.",
      expiredMsg: "انتهت صلاحية هذا الملف المؤقت.",
      statusQueued: "بالانتظار",
      statusProcessing: "قيد المعالجة",
      statusDownloading: "جارٍ التحميل",
      statusMerging: "جارٍ الدمج",
      statusUploading: "جارٍ التجهيز",
      statusCompleted: "مكتملة",
      statusFailed: "فاشلة",
      statusExpired: "منتهية",
      progressText: "{percent}% · {speed} · متبقٍ {eta}",
      expiresIn: "ينتهي الرابط خلال {time}.",
      previewFailed: "تعذّر تحميل المعاينة.",
      errorGeneric: "حدث خطأ. حاول مرة أخرى.",
      errorNetwork: "تعذّر الوصول إلى الخادم. قد يكون نائماً أو غير منشور بعد.",
      errorUnauthorized: "تم رفض مفتاح API. تحقّق من frontend/config.js.",
      errYOUTUBE_ACCESS_BLOCKED: "رفض يوتيوب عنوان IP لهذا الخادم (تحقق من الروبوت). هذا قيد من المصدر؛ جرّب مصدراً مصرّحاً به آخر.",
      errHOST_NOT_ALLOWED: "هذا المضيف غير موجود في قائمة المصادر المصرّح بها.",
      errINVALID_URL: "أدخل رابط وسائط عاماً صالحاً http(s).",
      errPRIVATE_ADDRESS_BLOCKED: "يشير هذا الرابط إلى عنوان خاص أو داخلي.",
      errRATE_LIMITED: "طلبات كثيرة جداً. انتظر قليلاً ثم حاول.",
      errFILE_TOO_LARGE: "حجم الوسائط أكبر مما يسمح به هذا الخادم المجاني.",
      errDURATION_TOO_LONG: "مدة الوسائط أطول مما يسمح به هذا الخادم المجاني.",
      errMEDIA_UNAVAILABLE: "الوسائط غير متاحة أو خاصة أو محجوبة إقليمياً.",
      errFORMAT_UNAVAILABLE: "هذه الجودة غير متاحة لهذه الوسائط.",
      errTIMEOUT: "انتهت مهلة التحميل. جرّب جودة أصغر.",
      errSTORAGE_FULL: "التخزين المؤقت ممتلئ. حاول لاحقاً.",
      errJOB_NOT_FOUND: "هذه المهمة لم تعد موجودة.",
      errEXPIRED: "انتهت صلاحية الملف المؤقت.",
      errJOB_ACTIVE: "المهمة ما زالت تعمل. انتظر حتى تنتهي.",
      errLIVE_NOT_SUPPORTED: "البث المباشر غير مدعوم.",
      unknown: "غير معروف",
    },
  };

  const els = {
    form: $("#download-form"),
    url: $("#media-url"),
    quality: $("#quality-select"),
    previewBtn: $("#preview-btn"),
    downloadBtn: $("#download-btn"),
    platform: $("#platform-badge"),
    backendBanner: $("#backend-banner"),
    error: $("#error-message"),
    statusRegion: $("#status-region"),
    previewCard: $("#preview-card"),
    thumbnail: $("#media-thumbnail"),
    mediaTitle: $("#media-title"),
    duration: $("#media-duration"),
    source: $("#media-source"),
    qualities: $("#media-qualities"),
    formats: $("#media-formats"),
    jobCard: $("#job-card"),
    jobStatus: $("#job-status"),
    jobMediaTitle: $("#job-media-title"),
    progressWrap: $("#job-progress-wrap"),
    progress: $("#job-progress"),
    progressBar: $("#job-progress-bar"),
    progressText: $("#job-progress-text"),
    jobMessage: $("#job-message"),
    jobError: $("#job-error"),
    jobExpiry: $("#job-expiry"),
    downloadLink: $("#download-link"),
    newJobBtn: $("#new-job-btn"),
    recent: $("#recent-jobs"),
    recentEmpty: $("#recent-empty"),
    clearRecent: $("#clear-recent"),
    langToggle: $("#lang-toggle"),
    langLabel: $("#lang-label"),
  };

  let lang = localStorage.getItem("fcm_lang");
  if (lang !== "ar" && lang !== "en") {
    lang = (navigator.language || "").toLowerCase().startsWith("ar") ? "ar" : "en";
  }
  let currentJobId = null;
  let pollTimer = null;
  let lastJob = null;
  let lastPreview = null;

  class AppError extends Error {
    constructor(code, message, status = 0) {
      super(message);
      this.code = code;
      this.status = status;
    }
  }

  function t(key) {
    return (I18N[lang] && I18N[lang][key]) || I18N.en[key] || key;
  }

  function applyLanguage() {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      const value = t(key);
      if (value) el.textContent = value;
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      el.placeholder = t(el.getAttribute("data-i18n-placeholder"));
    });
    els.langLabel.textContent = lang === "ar" ? "English" : "العربية";
    els.langToggle.setAttribute("aria-label", lang === "ar" ? "Switch to English" : "التبديل إلى العربية");
    els.backendBanner.hidden = !BACKEND_MISSING;
    if (lastPreview) renderPreview(lastPreview);
    if (lastJob) renderJob(lastJob);
    renderRecent();
  }

  function showError(err) {
    const code = err && err.code ? err.code : "";
    const localized = code ? t("err" + code.replace(/(^|_)([a-z])/g, (_, __, c) => c.toUpperCase())) : "";
    const known = localized && !localized.startsWith("err");
    const message = known
      ? localized
      : (err && err.message ? err.message : t("errorGeneric"));
    els.error.textContent = message;
    els.error.hidden = false;
    els.statusRegion.textContent = message;
  }

  function clearError() {
    els.error.hidden = true;
    els.error.textContent = "";
  }

  async function api(path, options = {}) {
    const headers = { "X-API-Key": API_KEY };
    if (options.body !== undefined) headers["Content-Type"] = "application/json";
    let response;
    try {
      response = await fetch(API_BASE + path, {
        method: options.method || "GET",
        headers,
        body: options.body === undefined ? undefined : JSON.stringify(options.body),
      });
    } catch (cause) {
      throw new AppError("NETWORK_ERROR", t("errorNetwork"), 0);
    }
    let data = null;
    const contentType = response.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
      data = await response.json().catch(() => null);
    }
    if (!response.ok) {
      const detail = data && data.detail;
      const code = (detail && detail.code) || "HTTP_" + response.status;
      const message = (detail && detail.message)
        || (typeof detail === "string" ? detail : null)
        || (response.status === 401 ? t("errorUnauthorized") : t("errorGeneric"));
      throw new AppError(code, message, response.status);
    }
    return data;
  }

  function absoluteUrl(path) {
    if (!path) return "";
    if (/^https?:\/\//i.test(path)) return path;
    return API_BASE + path;
  }

  function formatDuration(seconds) {
    if (seconds === null || seconds === undefined || Number.isNaN(Number(seconds))) return "—";
    const total = Math.round(Number(seconds));
    const h = Math.floor(total / 3600);
    const m = Math.floor((total % 3600) / 60);
    const s = total % 60;
    return h > 0
      ? `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`
      : `${m}:${String(s).padStart(2, "0")}`;
  }

  function formatBytes(bytes) {
    if (!bytes || Number.isNaN(Number(bytes))) return "—";
    const units = ["B", "KB", "MB", "GB"];
    let value = Number(bytes);
    let index = 0;
    while (value >= 1024 && index < units.length - 1) { value /= 1024; index += 1; }
    return `${value.toFixed(value >= 10 || index === 0 ? 0 : 1)} ${units[index]}`;
  }

  function formatSpeed(bytesPerSecond) {
    if (!bytesPerSecond) return "—";
    return `${formatBytes(bytesPerSecond)}/s`;
  }

  function formatEta(seconds) {
    if (seconds === null || seconds === undefined) return "—";
    const total = Math.max(0, Math.round(Number(seconds)));
    return total >= 60 ? `${Math.floor(total / 60)}m ${total % 60}s` : `${total}s`;
  }

  function platformFor(urlText) {
    let host = "";
    try { host = new URL(urlText).hostname.toLowerCase(); } catch { return null; }
    const rules = [
      [/(^|\.)youtube\.com$|^youtu\.be$/, "platformYouTube"],
      [/(^|\.)archive\.org$/, "platformArchive"],
      [/(^|\.)blender\.org$/, "platformBlender"],
      [/(^|\.)wikimedia\.org$/, "platformWikimedia"],
      [/(^|\.)vimeo\.com$/, "platformVimeo"],
      [/(^|\.)soundcloud\.com$/, "platformSoundCloud"],
      [/(^|\.)dailymotion\.com$/, "platformDailymotion"],
    ];
    for (const [pattern, key] of rules) {
      if (pattern.test(host)) return { host, key, known: true };
    }
    return { host, key: "platformUnknown", known: false };
  }

  function isProbablyValidUrl(value) {
    try {
      const parsed = new URL(value);
      return parsed.protocol === "http:" || parsed.protocol === "https:";
    } catch { return false; }
  }

  function updatePlatform() {
    const value = els.url.value.trim();
    const enabled = isProbablyValidUrl(value);
    els.previewBtn.disabled = !enabled;
    els.downloadBtn.disabled = !enabled;
    const platform = enabled ? platformFor(value) : null;
    if (!platform) {
      els.platform.hidden = true;
      return;
    }
    els.platform.hidden = false;
    els.platform.textContent = t(platform.key);
    els.platform.style.borderColor = platform.known ? "" : "rgba(251,191,36,.45)";
    els.platform.style.color = platform.known ? "" : "#fde68a";
  }

  function populateQualities(qualities) {
    const list = Array.isArray(qualities) && qualities.length ? qualities : ["best"];
    const previous = els.quality.value;
    els.quality.innerHTML = "";
    for (const quality of list) {
      const option = document.createElement("option");
      option.value = quality;
      option.textContent = quality === "audio" ? t("qualityAudio") : t("quality" + quality.charAt(0).toUpperCase() + quality.slice(1));
      els.quality.appendChild(option);
    }
    els.quality.value = list.includes(previous) ? previous : list[0];
    els.quality.disabled = list.length === 0;
  }

  function renderPreview(data) {
    lastPreview = data;
    els.previewCard.hidden = false;
    els.mediaTitle.textContent = data.title || t("unknown");
    els.duration.textContent = formatDuration(data.duration);
    els.source.textContent = data.extractor || t("unknown");
    els.qualities.textContent = (data.qualities || [])
      .map((q) => (q === "audio" ? t("qualityAudio") : t("quality" + q.charAt(0).toUpperCase() + q.slice(1))))
      .join(" · ");

    if (data.thumbnail) {
      els.thumbnail.src = data.thumbnail;
      els.thumbnail.alt = data.title || "";
      els.thumbnail.hidden = false;
    } else {
      els.thumbnail.removeAttribute("src");
      els.thumbnail.hidden = true;
    }

    els.formats.innerHTML = "";
    for (const fmt of (data.formats || []).slice(0, 30)) {
      const row = document.createElement("tr");
      const isAudio = (!fmt.vcodec || fmt.vcodec === "none") && fmt.acodec && fmt.acodec !== "none";
      row.innerHTML = `<td>${escapeHtml(fmt.label || fmt.format_id || "")}</td>`
        + `<td>${isAudio ? t("audio") : t("video")}</td>`
        + `<td>${formatBytes(fmt.filesize)}</td>`;
      els.formats.appendChild(row);
    }
  }

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (character) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[character]));
  }

  async function runPreview() {
    const url = els.url.value.trim();
    if (!isProbablyValidUrl(url)) {
      showError(new AppError("INVALID_URL", t("errINVALID_URL")));
      return;
    }
    clearError();
    els.previewBtn.disabled = true;
    els.previewBtn.textContent = t("previewing");
    try {
      const data = await api("/api/v1/probe", { method: "POST", body: { url } });
      renderPreview(data);
      populateQualities(data.qualities);
      els.statusRegion.textContent = data.title || "";
    } catch (err) {
      els.previewCard.hidden = true;
      showError(err);
    } finally {
      els.previewBtn.disabled = false;
      els.previewBtn.textContent = t("preview");
      updatePlatform();
    }
  }

  function statusMessage(status) {
    const map = {
      QUEUED: "queuedMsg",
      PROCESSING: "processingMsg",
      DOWNLOADING: "downloadingMsg",
      MERGING: "mergingMsg",
      UPLOADING: "uploadingMsg",
      COMPLETED: "completedMsg",
      FAILED: "failedMsg",
      EXPIRED: "expiredMsg",
    };
    return t(map[status] || "processingMsg");
  }

  function renderJob(job) {
    lastJob = job;
    currentJobId = job.job_id;
    els.jobCard.hidden = false;
    els.jobCard.dataset.jobId = job.job_id;
    els.jobMediaTitle.textContent = job.title || (lastPreview && lastPreview.title) || job.source_url || "";
    els.jobStatus.textContent = job.status || "UNKNOWN";
    els.jobStatus.className = "status status-" + String(job.status || "").toLowerCase();
    els.jobMessage.textContent = statusMessage(job.status);

    const hasProgress = typeof job.progress === "number" && job.status !== "COMPLETED";
    els.progressWrap.hidden = !hasProgress;
    if (hasProgress) {
      const percent = Math.max(0, Math.min(100, job.progress));
      els.progressBar.style.width = percent + "%";
      els.progress.setAttribute("aria-valuenow", String(Math.round(percent)));
      els.progressText.textContent = t("progressText")
        .replace("{percent}", percent.toFixed(0))
        .replace("{speed}", formatSpeed(job.speed))
        .replace("{eta}", formatEta(job.eta));
    }

    if (job.error) {
      const code = job.error.code || "ERROR";
      const key = "err" + code.replace(/(^|_)([a-z])/g, (_, __, c) => c.toUpperCase());
      const localized = t(key);
      els.jobError.textContent = `${code}: ${localized.startsWith("err") ? job.error.message : localized}`;
      els.jobError.hidden = false;
    } else {
      els.jobError.hidden = true;
      els.jobError.textContent = "";
    }

    if (job.status === "COMPLETED" && job.download_url) {
      const url = absoluteUrl(job.download_url) + (job.download_url.includes("?") ? "&" : "?") + "key=" + encodeURIComponent(API_KEY);
      els.downloadLink.href = url;
      els.downloadLink.hidden = false;
      els.progressWrap.hidden = true;
      if (job.expires_at) {
        const remaining = new Date(job.expires_at).getTime() - Date.now();
        els.jobExpiry.textContent = remaining > 0
          ? t("expiresIn").replace("{time}", formatEta(remaining / 1000))
          : t("expiredMsg");
        els.jobExpiry.hidden = false;
      }
      els.statusRegion.textContent = t("statusCompleted");
    } else {
      els.downloadLink.hidden = true;
      els.jobExpiry.hidden = true;
    }
  }

  async function startTracking(job) {
    if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
    renderJob(job);
    addRecent(job);
    const trackId = job.job_id;

    const tick = async () => {
      if (currentJobId !== trackId) return true;
      try {
        const latest = await api("/api/v1/jobs/" + encodeURIComponent(trackId));
        renderJob(latest);
        updateRecent(latest);
        const finished = ["COMPLETED", "FAILED", "EXPIRED"].includes(latest.status);
        if (finished && pollTimer) { clearInterval(pollTimer); pollTimer = null; }
        return finished;
      } catch (err) {
        if (err.status === 404 || err.status === 410) {
          if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
          return true;
        }
        showError(err);
        return false;
      }
    };

    const done = await tick();
    if (!done && currentJobId === trackId) {
      pollTimer = setInterval(tick, 2000);
    }
  }

  async function submitJob(event) {
    event.preventDefault();
    const url = els.url.value.trim();
    if (!isProbablyValidUrl(url)) {
      showError(new AppError("INVALID_URL", t("errINVALID_URL")));
      return;
    }
    clearError();
    els.downloadBtn.disabled = true;
    els.downloadBtn.setAttribute("aria-busy", "true");
    try {
      const job = await api("/api/v1/jobs", {
        method: "POST",
        body: { url, quality: els.quality.value || "best" },
      });
      await startTracking(job);
    } catch (err) {
      showError(err);
    } finally {
      els.downloadBtn.disabled = false;
      els.downloadBtn.removeAttribute("aria-busy");
      updatePlatform();
    }
  }

  function readRecent() {
    try {
      const parsed = JSON.parse(localStorage.getItem("fcm_jobs") || "[]");
      return Array.isArray(parsed) ? parsed.slice(0, 8) : [];
    } catch { return []; }
  }

  function writeRecent(items) {
    localStorage.setItem("fcm_jobs", JSON.stringify(items.slice(0, 8)));
  }

  function addRecent(job) {
    const items = readRecent().filter((item) => item.job_id !== job.job_id);
    items.unshift({
      job_id: job.job_id,
      title: job.title || job.source_url,
      status: job.status,
      requested_quality: job.requested_quality,
      created_at: job.created_at || new Date().toISOString(),
    });
    writeRecent(items);
    renderRecent();
  }

  function updateRecent(job) {
    const items = readRecent();
    const index = items.findIndex((item) => item.job_id === job.job_id);
    if (index >= 0) {
      items[index] = { ...items[index], status: job.status, title: job.title || items[index].title };
      writeRecent(items);
      renderRecent();
    }
  }

  function renderRecent() {
    const items = readRecent();
    els.recent.innerHTML = "";
    els.recentEmpty.hidden = items.length > 0;
    for (const item of items) {
      const li = document.createElement("li");
      const title = document.createElement("span");
      title.className = "recent-title";
      title.textContent = item.title || item.job_id;

      const meta = document.createElement("span");
      meta.className = "recent-meta";
      meta.textContent = `${item.status || ""} · ${item.requested_quality || ""}`;

      const actions = document.createElement("span");
      actions.className = "recent-actions";

      const view = document.createElement("button");
      view.type = "button";
      view.className = "btn btn-ghost btn-small";
      view.textContent = t("view");
      view.addEventListener("click", async () => {
        clearError();
        try {
          const job = await api("/api/v1/jobs/" + encodeURIComponent(item.job_id));
          await startTracking(job);
          els.jobCard.scrollIntoView({ behavior: "smooth", block: "start" });
        } catch (err) {
          showError(err);
        }
      });

      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "btn btn-ghost btn-small";
      remove.textContent = t("delete");
      remove.addEventListener("click", async () => {
        try {
          await api("/api/v1/jobs/" + encodeURIComponent(item.job_id), { method: "DELETE" });
        } catch (err) {
          if (err.status !== 404 && err.status !== 409) { showError(err); return; }
        }
        writeRecent(readRecent().filter((entry) => entry.job_id !== item.job_id));
        if (currentJobId === item.job_id) {
          currentJobId = null;
          lastJob = null;
          els.jobCard.hidden = true;
          if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
        }
        renderRecent();
      });

      actions.append(view, remove);
      li.append(title, meta, actions);
      els.recent.appendChild(li);
    }
  }

  els.form.addEventListener("submit", submitJob);
  els.previewBtn.addEventListener("click", runPreview);
  els.url.addEventListener("input", updatePlatform);
  els.url.addEventListener("change", updatePlatform);
  els.newJobBtn.addEventListener("click", () => {
    currentJobId = null;
    lastJob = null;
    if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
    els.jobCard.hidden = true;
    els.url.value = "";
    els.url.focus();
    clearError();
    updatePlatform();
    els.jobCard.removeAttribute("data-job-id");
  });
  els.clearRecent.addEventListener("click", () => {
    writeRecent([]);
    renderRecent();
  });
  els.langToggle.addEventListener("click", () => {
    lang = lang === "ar" ? "en" : "ar";
    localStorage.setItem("fcm_lang", lang);
    applyLanguage();
  });

  applyLanguage();
  updatePlatform();
})();
