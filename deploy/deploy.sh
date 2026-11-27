#!/bin/sh
# Copies the app to the Pi and (re)installs the systemd timer.
# Run from WSL/Linux in the repository root:  sh deploy/deploy.sh [user@host]
set -e
HOST=${1:-pi@10.0.0.50}
DIR=/home/pi/sh-display

cd "$(dirname "$0")/.."
rsync -a --delete --exclude __pycache__ --exclude state shdisplay deploy "$HOST:$DIR/"
rsync -a --chmod=F600 config.ini serviceAccount.json "$HOST:$DIR/"

ssh "$HOST" "sudo cp $DIR/deploy/sh-display.service $DIR/deploy/sh-display.timer /etc/systemd/system/ \
  && sudo systemctl daemon-reload \
  && sudo systemctl enable --now sh-display.timer \
  && sudo systemctl start sh-display.service \
  && systemctl list-timers sh-display.timer --no-pager"
