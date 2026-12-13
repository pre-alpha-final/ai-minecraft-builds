# INTERNAL CALLBACK - do not run manually. Wait for all eight plot areas.
execute if score ls_active ls24_install matches 1 if score ls_phase ls24_install matches 2 if score ls_ready ls24_install matches 0..7 run scoreboard players add ls_ready ls24_install 1
execute if score ls_active ls24_install matches 1 if score ls_phase ls24_install matches 2 if score ls_ready ls24_install matches 8 run schedule delay add _theme_park_lantern_skies_remove_tickingarea 2 replace
execute if score ls_active ls24_install matches 1 if score ls_phase ls24_install matches 5 if score ls_ready ls24_install matches 0..7 run scoreboard players add ls_ready ls24_install 1
execute if score ls_active ls24_install matches 1 if score ls_phase ls24_install matches 5 if score ls_ready ls24_install matches 8 run schedule delay add _theme_park_lantern_skies_remove_tickingarea 2 replace
