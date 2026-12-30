# Reporting and account safety

- Existing blocking and friendship controls are respected by matchmaking and
  rematches; verify legacy rooms and all moderation workflows on staging.
- The authenticated reporting endpoint accepts a player and an abuse, cheating,
  spam or other reason. The reporter can see their own reports, not other
  players' reports. Duplicate open reports are prevented; authorized Django
  administrators review them.
- Password-authenticated users may request account deletion by re-entering
  their password and typing DELETE exactly. Pending requests can be cancelled
  with password confirmation and CANCEL. Requests are recorded, not executed.
- No account, wallet, game history, personal data or authentication session is
  automatically erased by this feature.
- Before launch, establish a staffed moderation process, review permissions,
  define retention and appeals, implement and test actual deletion/anonymization
  with reauthentication and session revocation, and publish support and privacy
  information. This queue is not a completed self-service account deletion
  feature.

Use only disposable accounts for test reports and deletion requests.
