from django.core.mail.backends import console


class EmailBackend(console.EmailBackend):
    """Print mails as plain text.

    Django's console backend prints the MIME source, where a Korean body is
    base64 and its links cannot be read or clicked.
    """

    def write_message(self, message):
        text = (
            f"제목: {message.subject}\n"
            f"보낸 사람: {message.from_email}\n"
            f"받는 사람: {', '.join(message.to)}\n\n"
            f"{message.body}\n{'-' * 79}\n"
        )
        # A Windows console or redirected file may not be able to show every
        # character (e.g. an emoji under cp949). Replace those instead of failing.
        encoding = getattr(self.stream, "encoding", None) or "utf-8"
        self.stream.write(text.encode(encoding, "replace").decode(encoding))
