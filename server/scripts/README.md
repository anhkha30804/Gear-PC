# Production seed

Seed chạy bằng Java trong bootstrap của `catalog-service`, không cần Node/npm.
Mặc định CLI/Compose gộp ba dataset: `seed/catalog_seed.json`,
`seed/pc_catalog_seed.json` và `seed/gear_catalog_seed.json`. Có thể thay bằng
`SEED_FILES` (danh sách path/resource phân tách bằng dấu phẩy).

```sh
# Từ backend/, sau khi export runtime env vào shell:
mvn -pl catalog-service -am -Pseed-prod -DskipTests package

# Hoặc dùng JAR đã build:
java -jar catalog-service/target/catalog-service-0.0.1-SNAPSHOT.jar --seed-prod

# Trên server từ infra/ (image đã publish):
./scripts/seed-prod.sh
```

CLI chỉ INSERT bản ghi còn thiếu, bỏ qua bản ghi đã có. Nó migrate ba database,
chuẩn bị taxonomy/template và kiểm tra sản phẩm bằng validator của catalog,
tải ảnh nguồn lên S3, rồi commit identity → media → catalog. UUID được ánh xạ theo
natural key để liên kết đúng dữ liệu đã tồn tại. ID, metadata, giá, tồn kho và trạng
thái cũ được giữ. Biến thể mới trong JSON là `ACTIVE` với tồn kho `0`: sản phẩm
hiện công khai là “Hết hàng” và không thể mua. Seed không đổi trạng thái biến thể
đã tồn tại. Với DB đã seed từ bản JSON cũ, chạy đúng một lần
`scripts/publish-seeded-catalog.sql` trên `catalog_db`:

```sh
psql "$CATALOG_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/publish-seeded-catalog.sql
```

Script chỉ công bố 2.389 biến thể của tài khoản seed và có thể chạy lại mà
không ghi đè trạng thái đã công bố. Sau đó gọi
`POST /sync-service/products/sync` bằng token ADMIN để rebuild Meilisearch.

Để đặt tồn kho 100 và `ACTIVE` cho toàn bộ sản phẩm/biến thể seed (ghi đè
`quantity` hiện có của các dòng seed), chạy `scripts/stock-seeded-catalog.sql`
trên `catalog_db` rồi sync lại Meilisearch như trên:

```sh
psql "$CATALOG_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/stock-seeded-catalog.sql
```

| Env | Giá trị / mục đích |
| --- | --- |
| `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_USER` | Mặc định `localhost`, `5433`, `postgres` |
| `POSTGRES_PASSWORD` | Bắt buộc, không có password mặc định |
| `SPRING_DATASOURCE_URL/USERNAME/PASSWORD` | Ưu tiên khi chạy image; URL catalog làm base cho ba DB |
| `IDENTITY_DB`, `MEDIA_DB`, `CATALOG_DB` | Mặc định `identity_db`, `media_db`, `catalog_db` |
| `S3_ENDPOINT`, `S3_REGION`, `S3_BUCKET` | Endpoint bắt buộc khi có ảnh thiếu; region `us-east-1`, bucket `pcshop-media` |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | S3 client key tạo trong Admin UI; không phải admin UI password |
| `S3_PUBLIC_BASE_URL` | Public origin, ví dụ `https://gearpc-files.lamdx4.duckdns.org`, không thêm bucket |
| `SEED_IMAGE_WORKERS` | Tối đa số ảnh tải đồng thời, mặc định `8`, phạm vi `1..32` |
| `SEED_FILES` | Danh sách JSON/resource gộp theo ID; Compose mặc định dùng components + PC + gear |
| `SEED_FILE` | Dataset đơn lẻ tương thích ngược; chỉ dùng khi `SEED_FILES` không có |
| `SYNC_URL`, `SYNC_TOKEN` | Tùy chọn POST rebuild search sau commit; token ADMIN |

Bucket và credentials phải tồn tại trước seed. Cần quyền kiểm tra bucket, đọc/ghi
object; public-read bucket/object phục vụ URL ảnh. CLI không tạo bucket hoặc policy.
`files.storage_provider=S3`, key dạng `seed/catalog/<file-UUID>/<original-name>`,
URL dạng `<public-origin>/<bucket>/<key>`. Dung lượng/MIME lấy từ object thật.

Ảnh upload dở được giữ và tái sử dụng qua HEAD khi chạy lại; không ghi đè object.
URL nguồn không còn trả ảnh (404/HTML/timeout) được ghi trong log rồi bỏ qua cùng
liên kết ảnh đó; sản phẩm vẫn được seed. Chạy lại sẽ thử ảnh còn thiếu. Lỗi S3
hoặc database vẫn làm seed thất bại. Ảnh JPEG/PNG/WebP có MIME nguồn sai được
nhận diện từ bytes trước khi upload.
Metadata `EXTERNAL`/Cloudinary đã tồn tại cũng được giữ nguyên, không tự migrate.
Ba DB có transaction riêng: validation/S3 lỗi rollback seed rows chưa commit;
lỗi giữa các lần commit được báo rõ DB đã commit để chạy lại an toàn. Flyway
migrations vẫn commit độc lập. Search lỗi làm CLI exit lỗi nhưng không rollback
data đã commit; chỉ chạy lại sync nếu cần.

Lần đầu 14.600 file nguồn/17.237 gallery records có thể vượt thời gian CD;
chạy seed thủ công trước release đầu.
Không ghi credentials vào JSON/JAR/Git. Spring/Maven không tự đọc `.env.docker`;
Compose wrapper của infra inject env khi chạy image.

## Seed spec corrections

`seed/catalog_seed.json` carried 13 spec values that contradicted their own product name
(Ryzen 5 7600X listed 8 cores / 16 threads; AMD publishes 6 / 12). The JSON is corrected, so a
fresh seed is right. A database seeded earlier keeps the old values until
`scripts/fix-seeded-specs.sql` is run once (guarded by the previous value, safe to rerun). It
changes `products.specifications` (and `updated_at`) of 12 seed-owned rows only.

Applying it safely:

1. `fix-seeded-specs.dryrun.sql` (SELECT only): every row must show `seed_owner = t` and `guard_matches = t`.
2. Back up first: `pg_dump -t products catalog_db > products.backup.sql` (about 2.4 MB).
3. Apply `fix-seeded-specs.sql`; expect `applied: 13 of 13` (a rerun prints `0 of 13`).
4. `fix-seeded-specs.rollback.sql` restores the previous values the same guarded way.
5. Search index: with the Debezium connector registered (`infra/config/debezium/catalog-connector.json`),
   the `products` row change reaches `sync-service` through `catalog.changed` and reindexes by itself. If
   no connector is registered, the index only follows through `POST /products/sync` (ADMIN, full rebuild).
   Check `GET /connectors` on Kafka Connect and `pg_replication_slots` before relying on CDC.

## Specs for the PC compatibility rules

`fill-build-specs.sql` adds specs that 159 seed-owned products lack and the compatibility rules need: `m2_slots`,
`power_connectors`, and three new attributes, `psu_form_factor`, `supported_psu_form_factors` and `psu_included`. It only adds
absent keys, so a rerun changes nothing. Same steps as above: `fill-build-specs.dryrun.sql` (expect 159 / 0 / 0 / 159), back
up, apply (expect `159 of 159`), undo with `fill-build-specs.rollback.sql`.

`fix-build-specs.sql` then corrects 46 wrong values of the same kind (34 `m2_slots`, 8 `ram_slots`, 4
`supported_form_factors`), each guarded by the old value. Dry run: every row must show `seed_owner = t` and
`guard_matches = t`; apply: `46 of 46`; undo with `fix-build-specs.rollback.sql`.

`assume-atx-psu-size.sql` last fills an **assumed** `"ATX"` where no source gave the size: `psu_form_factor` of 81 power
supplies whose name does not say SFX, and `supported_psu_form_factors` of 139 cases that take an ATX mainboard. Dry run: expect
81 / 81 / 0 and 139 / 139 / 0; apply: `220 of 220`; undo with `assume-atx-psu-size.rollback.sql`. The other 94 cases (mATX and
ITX only) are left out because many of those need an SFX supply.

`fill-searched-specs.sql` then fills 129 values looked up one model at a time (34 `m2_slots`, 65 `supported_psu_form_factors`, 30
`max_psu_length_mm`); its data file names the page of every value. Dry run: expect 34, 30 and 65, all to fill; apply: `129 of 129`;
undo with `fill-searched-specs.rollback.sql`.

`fix-case-specs.sql` corrects 12 wrong sizes of 5 cases, each guarded by the old value. Dry run: every row must show
`seed_owner = t` and `guard_matches = t`; apply: `12 of 12`; undo with `fix-case-specs.rollback.sql`.

`fix-part-specs.sql` corrects 32 wrong values of 27 products the same way: CPUs marked as having integrated graphics, core counts,
RAM types a CPU takes, VRAM of two cards and one server RAM. Six of them were already right in the seed, so a database that never
had them wrong shows `guard_matches = f` for those and applies `26 of 32`. Undo with `fix-part-specs.rollback.sql`, only where all
32 were applied.

`seed/catalog_seed.json` carries all of these values, so only a database seeded earlier needs the six scripts.

## Wrong SSD prices

`fix-ssd-prices.sql` corrects the price of two Samsung SSDs that cost less than smaller drives of the same model: 980 PRO 2TB
(2,590,000 to 12,500,000 VND) and 9100 Pro 4TB (5,290,000 to 49,990,000 VND). Dry run: both rows must show `seed_owner = t` and
`guard_matches = t`; apply: `2 of 2`; undo with `fix-ssd-prices.rollback.sql`. The seed file already has the new prices. The search
index keeps the old price until CDC or `POST /products/sync` updates it.

Most values come from [BuildCores OpenDB](https://github.com/buildcores/buildcores-open-db), licensed under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): non-commercial use only, the seed file included. The data files name the source
of every row and what was changed.
