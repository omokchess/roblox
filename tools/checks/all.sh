# 전체 검사(병렬, 약 35초). 기대: 모든 줄 "0 <이름>", selene 0 errors, check_roblox_api 는 옛 UIListLayout.Wraps 2건만, "0 card_read 실패". 돌리기: bash tools/checks/all.sh
cd "/c/PROJECT-EDIT(by roblox)"; export PATH="$PATH:/c/Users/hhksh/AppData/Local/Microsoft/WinGet/Packages/Lune.Lune_Microsoft.Winget.Source_8wekyb3d8bbwe"
t=$(mktemp -d)
for f in mob_test sandworm_test geo_rules_test tower_test run_system_tests party_preset_test job_base_test field_party_test party_no_qte_test explored_test field_health_test callisto_test boss_debug_test florist_test puppeteer_test attuner_melt_bonus_test bind_test pulsar_test quasar_test warmonger_test warmonger_cards_test quasar_cards_test combat/test_motion_math combat/test_motion_import combat/test_recover combat/test_sheath combat/test_spin combat/smoke_director ui/gui_shot ui/tower_shot ui/trial_test ui/formation_test step_test; do
  (lune run tools/$f.luau > $t/$(basename $f) 2>&1; r=$?; echo "$r $f"; [ $r -ne 0 ] && head -5 $t/$(basename $f)) &
  while [ $(jobs -rp | wc -l) -ge 8 ]; do wait -n; done
done
(selene src/shared src/client src/server 2>&1 | grep -E "errors|warnings") & (python tools/combat/check_fx.py 2>&1 | tail -1) & (python tools/check_roblox_api.py 2>&1 | tail -3) & (echo "$(lune run tools/ui/card_read.luau --check 2>&1 | grep -c '^실패') card_read 실패") &
wait
