# Snapshot of the protected game directories on the server (run before AND after every portal deploy; outputs must be identical).
# Usage: ssh -i ~/.ssh/aliyun_deploy_ed25519 admin@43.108.10.135 'bash -s' < tools/snap_games.sh > snap-before.txt
cd /var/www/games && for d in autorace mecha gta racing magic sky-dash monsters; do
  if [ -d "$d" ]; then
    printf "%s files=%s bytes=%s sum=%s\n" "$d" "$(find "$d" -type f | wc -l)" "$(du -sb "$d" | cut -f1)" "$(find "$d" -type f -printf '%P %s %T@\n' | sort | md5sum | cut -c1-12)"
  else
    printf "%s MISSING\n" "$d"
  fi
done
