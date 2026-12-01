# Jamie Nicole Books: Pinterest pins

Pin images for jamienicolebooks.com. Edit `pins.json`, push, and the
"Build pins" action fetches the art from the site and renders 1000x1500 PNGs into `pins/`.
`scripts/make_schedule.py` writes the posting schedule.

Fonts: Playfair Display and Source Sans 3, SIL Open Font License (see fonts/OFL.txt).

## Video pins
IFTTT's Pinterest action only takes images, so video pins go through Pinterest's own bulk upload.
The build copies the Higgsfield clips listed in pins.json "videos" into videos/. Then run
`python3 scripts/make_schedule.py OWNER/REPO START --video-start YYYY-MM-DD` and upload
pinterest_video_bulk.csv in Pinterest: Settings > Import content > Upload .csv. Keep the dates
within 30 days of the upload.

## Video stills as art

`stills/` holds frames taken from the Higgsfield videos. An art value in `pins.json` that doesn't start with `http` is a path inside this repo, and `scripts/fetch_art.py` copies it into `art/` instead of downloading it.
