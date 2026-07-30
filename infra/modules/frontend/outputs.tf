output "site_id" {
  description = "Firebase Hosting のサイト ID"
  value       = google_firebase_hosting_site.this.site_id
}

output "default_url" {
  description = "Firebase Hosting の既定 URL"
  value       = google_firebase_hosting_site.this.default_url
}
