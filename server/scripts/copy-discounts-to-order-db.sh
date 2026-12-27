#!/usr/bin/env bash
# Copies the discounts of the former promotion-service from promotion_db to order_db. Run it once, after order-service
# has started with migration V10 and before anybody creates a discount there. All or nothing; promotion_db is only read.
#   ./copy-discounts-to-order-db.sh [container] [source database] [target database]
set -euo pipefail

container="${1:-pcshop-postgres}"
source_db="${2:-promotion_db}"
target_db="${3:-order_db}"

count() { # database, table
  docker exec "$container" psql -U postgres -d "$1" -Atqc "SELECT count(*) FROM $2"
}

if [ "$(count "$target_db" discounts)" != 0 ]; then
  echo "$target_db already has discounts; nothing was copied." >&2
  exit 1
fi

# The dump is complete before anything is written, and goes in as one transaction. pg_dump clears the search_path, but the
# triggers that check the targets of a discount run at the commit and need it.
docker exec "$container" bash -c "set -euo pipefail; dump=\$(mktemp); trap 'rm -f \$dump' EXIT
  pg_dump -U postgres --data-only -t discounts -t discount_categories '$source_db' > \$dump
  echo 'SET search_path = public;' >> \$dump
  psql -U postgres -d '$target_db' -q --single-transaction -v ON_ERROR_STOP=1 -f \$dump >/dev/null"

for table in discounts discount_categories; do
  from="$(count "$source_db" "$table")"
  to="$(count "$target_db" "$table")"
  echo "$table: $from in $source_db, $to in $target_db"
  [ "$from" = "$to" ] || { echo "The numbers differ." >&2; exit 1; }
done
