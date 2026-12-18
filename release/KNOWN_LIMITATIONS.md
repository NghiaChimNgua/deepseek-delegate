# Known limitations

## Platforms

- **Windows:** a full delegation with a real Claude model has not been tested. Windows 10 and Windows 11 on x64 have not been tested. See [WINDOWS_VALIDATION.md](WINDOWS_VALIDATION.md).
- **Python:** use 3.11, 3.12 or 3.13. Other versions lack packages on at least one system.
- **Windows paths of about 260 characters or more** may be refused as "outside DEEPSEEK_VAULT". No file is sent in that case.
- **Windows PowerShell 5.1** can show wrong accents when you save command-line output to a variable or file. Claude Code is not affected.

## Agent Orchestra

Not supported. `SKILL.md` forbids connectors, and Agent Orchestra uses connectors. The tool works there technically, but every agent of the project gets it, and a session in bypass mode does not ask before a call. See [ISS-11](ISS-11-POLICY-PROPOSAL.md).

## Behaviour

| Issue | Limitation | What to do |
|---|---|---|
| ISS-04 | A dropped connection is not retried | Send the call again |
| ISS-07 | A 401 error does not say which key was used | `DEEPSEEK_API_KEY` wins over the Keychain. Restart Claude Code after a change |
| ISS-12 | A stalled connection can block the tool for up to 30 minutes | Stop the call and send it again |
| ISS-13 | A gateway error page gives an unclear JSON error | Try again later |
| ISS-14 | If DeepSeek rejects the answer length twice, the message says to edit the script | Update to a newer version |
| ISS-17 | Without `DEEPSEEK_VAULT`, a task without files still makes a paid call | Register the server as in the README |
| - | A cut-off answer is marked with a warning, not as an error | Split the task |
