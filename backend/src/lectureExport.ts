import { fileURLToPath } from 'node:url'
import { Document, Packer, Paragraph } from 'docx'
import PDFDocument from 'pdfkit'

export const lectureFormats = {
  txt: 'text/plain; charset=utf-8',
  docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  pdf: 'application/pdf',
}

export type LectureFormat = keyof typeof lectureFormats

const pdfFont = fileURLToPath(new URL('../assets/fonts/NotoSans-Regular.ttf', import.meta.url))

export function exportLecture(text: string, format: LectureFormat): string | Promise<Buffer> {
  if (format === 'txt') return text
  // Word XML and embedded PDF fonts expect printable text and standard whitespace.
  const printable = text.replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, '').trimEnd()
  if (format === 'docx') {
    const document = new Document({
      title: 'InclusiveTalk',
      styles: { default: { document: { run: { font: 'Arial', size: 24 } } } },
      sections: [{ children: printable.split(/\r?\n/).map(line => new Paragraph(line)) }],
    })
    return Packer.toBuffer(document)
  }

  return new Promise((resolve, reject) => {
    const document = new PDFDocument({ size: 'A5', margin: 32, info: { Title: 'InclusiveTalk' } })
    const chunks: Buffer[] = []
    document.on('data', chunk => chunks.push(chunk))
    document.once('end', () => resolve(Buffer.concat(chunks)))
    document.once('error', reject)
    document.font(pdfFont).fontSize(13).text(printable, { lineGap: 3 })
    document.end()
  })
}
