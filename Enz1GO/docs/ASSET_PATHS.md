
# Blockman GO asset paths

Paths are relative to the extracted base APK package directory:

unpacked/apk_contents/com.sandboxol.blockymods-5821/

These are references only. The original images/audio/SVGA resources are not copied into this repository.

## Blockman GO logo

The standalone Blockman GO logo is:

res/mipmap-xhdpi-v4/splash_logo.webp

Do not confuse it with res/mipmap-xhdpi-v4/s_splash_logo.webp, which is the GVERSE logo.

## Main screen / hall entrance background

res/layout/activity_start_mc.xml contains a full-screen ImageView (ivBgPic). The XML does not set a static src; the image is assigned dynamically by app code.

Related promotional/background images:

- res/drawable-xxhdpi-v4/blockman_land_1.webp
- res/drawable-xxhdpi-v4/blockman_land_2.png
- res/drawable-xxhdpi-v4/blockman_land_3.webp
- res/drawable-xxhdpi-v4/blockman_land_4.webp
- res/drawable-xxhdpi-v4/blockman_land_5.webp

The animated hall entrance uses SVGA layers:

- assets/hall_entrance_background.svga
- assets/hall_entrance_midground.svga
- assets/hall_entrance_go.svga
- res/drawable-nodpi-v4/hall_entrance_foreground.png

## Game loading music

assets/resources/Media/Sound/bgm/loading.mp3

## Game loading backgrounds

- Landscape: res/mipmap-nodpi-v4/gameloading.png
- Portrait: res/mipmap-nodpi-v4/gameloading_vertical.webp

The Android loading screen uses res/drawable/game_loading_window_background.xml, which references the gameloading mipmap resource.

The game UI atlas is:

- assets/resources/Media/GUI/imageset/gameloading.png
- assets/resources/Media/GUI/imageset/gameloading.json

Its atlas contains the block_mods_bg element.