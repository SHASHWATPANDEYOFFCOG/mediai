// Mandatory safety banner. Rendered in the root layout so it appears on EVERY page.
// Slim top strip; the full disclaimer text lives on each result surface.

export default function DisclaimerBanner() {
  return (
    <div
      role="note"
      className="w-full bg-amber-50 px-4 py-1.5 text-center text-xs text-amber-900 dark:bg-amber-950/60 dark:text-amber-200"
    >
      <span className="font-semibold">Decision support, not diagnosis.</span> MediAI is a research
      prototype on synthetic data — not an FDA-cleared device. Always confirm with a clinician.
    </div>
  );
}
