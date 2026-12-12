//! Homelab build only (copied to src/ by .github/scripts/patch_custom_server.py).
//!
//! Every device gets its own random permanent password on first start. The password is encrypted to
//! the homelab's public key, signed with the device key the ID server already knows, and posted to
//! the homelab until it is acknowledged. Nothing reusable is baked into the published binary, and
//! neither the plaintext nor anything that unlocks the sealed copy stays on the device.
use hbb_common::{
    anyhow::anyhow,
    bail,
    config::{self, Config},
    log,
    password_security::symmetric_crypt,
    rand::{rngs::OsRng, Rng},
    serde_json::json,
    sodiumoxide::{
        base64::{decode, encode, Variant},
        crypto::{box_, sealedbox, sign},
    },
    tokio, ResultType,
};
use std::{path::PathBuf, sync::Once, time::Duration};

/// X25519 public key; the private half never leaves the homelab.
const SEAL_PK: &str = "@SEAL_PK@";
const URL: &str = "@ENROLL_URL@";
const SIGN_CONTEXT: &str = "hl-enroll-v1";
const PENDING_FILE: &str = "homelab_enroll.pending";
const PASSWORD_LEN: usize = 16;
// No look-alikes (0/o, 1/l/i): it may have to be typed by hand.
const ALPHABET: &[u8] = b"abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789";
const RETRY_FIRST_SECS: u64 = 10;
const RETRY_MAX_SECS: u64 = 60;

/// Call once the host configuration is loaded and synced, from the process that owns it.
pub fn start() {
    static ONCE: Once = Once::new();
    ONCE.call_once(|| {
        if let Err(err) = prepare() {
            // No password means nobody gets in; the next start tries again.
            log::error!("homelab enroll: no password set: {err}");
            return;
        }
        if let Err(err) = std::thread::Builder::new()
            .name("homelab-enroll".into())
            .spawn(deliver)
        {
            log::error!("homelab enroll: could not start: {err}");
        }
    });
}

fn pending_path() -> PathBuf {
    Config::path(PENDING_FILE)
}

/// Sets the device password if it has none. The sealed copy is written first: a crash in between
/// leaves a copy without a password, which the next start simply replaces.
fn prepare() -> ResultType<()> {
    if Config::has_local_permanent_password() {
        return Ok(());
    }
    let password = generate();
    write_pending(&seal(&password)?)?;
    set_password(&password)?;
    log::info!("homelab enroll: device password generated");
    Ok(())
}

fn generate() -> String {
    (0..PASSWORD_LEN)
        .map(|_| ALPHABET[OsRng.gen_range(0..ALPHABET.len())] as char)
        .collect()
}

fn seal(password: &str) -> ResultType<String> {
    let pk = decode(SEAL_PK, Variant::Original)
        .ok()
        .and_then(|pk| box_::PublicKey::from_slice(&pk))
        .ok_or_else(|| anyhow!("bad sealing key"))?;
    Ok(encode(
        sealedbox::seal(password.as_bytes(), &pk),
        Variant::Original,
    ))
}

fn write_pending(sealed: &str) -> ResultType<()> {
    let path = pending_path();
    if let Some(dir) = path.parent() {
        std::fs::create_dir_all(dir)?;
    }
    let tmp = path.with_extension("tmp");
    std::fs::write(&tmp, sealed)?;
    std::fs::rename(&tmp, &path)?;
    Ok(())
}

/// The manual setter is locked in this build (disable-change-permanent-password), so this stores the
/// salted hash in the same format through the service sync path, which validates it.
fn set_password(password: &str) -> ResultType<()> {
    let salt = Config::get_auto_password(32);
    let h1 = config::compute_permanent_password_h1(password, &salt);
    let hashed = "00".to_owned() + &encode(h1, Variant::Original);
    let encrypted =
        symmetric_crypt(hashed.as_bytes(), true).map_err(|_| anyhow!("encryption failed"))?;
    let storage = "01".to_owned() + &encode(encrypted, Variant::Original);
    Config::set_permanent_password_storage_for_sync(&storage, &salt)?;
    if !Config::has_local_permanent_password() {
        bail!("password was not stored");
    }
    Ok(())
}

fn body(id: &str, sealed: &str, sk: &[u8], ts: i64) -> ResultType<String> {
    let sk = sign::SecretKey::from_slice(sk).ok_or_else(|| anyhow!("no device key"))?;
    let message = format!("{SIGN_CONTEXT}|{id}|{ts}|{sealed}");
    let sig = sign::sign_detached(message.as_bytes(), &sk);
    Ok(json!({
        "id": id,
        "ts": ts,
        "sealed": sealed,
        "sig": encode(sig.to_bytes(), Variant::Original),
    })
    .to_string())
}

#[tokio::main(flavor = "current_thread")]
async fn deliver() {
    let mut wait = RETRY_FIRST_SECS;
    loop {
        let sealed = match std::fs::read_to_string(pending_path()) {
            Ok(sealed) if !sealed.is_empty() => sealed,
            _ => return,
        };
        match post(&sealed).await {
            Ok(true) => {
                // Only drop the copy that was acknowledged.
                if std::fs::read_to_string(pending_path()).ok().as_deref() == Some(sealed.as_str())
                {
                    std::fs::remove_file(pending_path()).ok();
                }
                log::info!("homelab enroll: delivered");
                return;
            }
            // Expected until the device is approved.
            Ok(false) => {}
            Err(err) => log::debug!("homelab enroll: {err}"),
        }
        tokio::time::sleep(Duration::from_secs(wait)).await;
        wait = (wait * 2).min(RETRY_MAX_SECS);
    }
}

async fn post(sealed: &str) -> ResultType<bool> {
    let id = Config::get_id();
    if id.is_empty() {
        return Ok(false);
    }
    let body = body(
        &id,
        sealed,
        &Config::get_key_pair().0,
        hbb_common::chrono::Utc::now().timestamp(),
    )?;
    let (status, answer) = crate::post_request_with_status(URL.to_owned(), body, "").await?;
    Ok(status == 200 && answer.trim() == "stored")
}
