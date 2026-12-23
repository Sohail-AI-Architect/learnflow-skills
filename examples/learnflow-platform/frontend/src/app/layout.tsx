import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'LearnFlow - AI-Powered Learning Platform',
  description: 'Personalized learning paths powered by AI agents',
}

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}
