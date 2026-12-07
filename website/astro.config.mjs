import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

export default defineConfig({
  site: 'https://seyalco.github.io',
  base: '/Asset-Ledger-Protocol',
  integrations: [
    starlight({
      title: 'Asset Ledger Protocol (ALP)',
      description:
        'Versioned binary assets, provable designer ownership. Zero Git LFS bloat — lightweight Git ledgers + rclone cloud vaulting + local ALP Studio Web GUI.',
      social: [
        {
          icon: 'github',
          label: 'GitHub',
          href: 'https://github.com/seyalco/Asset-Ledger-Protocol',
        },
      ],
      customCss: ['./src/styles/custom.css'],
      components: {
        Head: './src/components/Head.astro',
      },
      sidebar: [
        {
          label: 'Getting Started',
          items: [
            { label: 'Installation & Setup', slug: 'getting-started/installation' },
            { label: 'Why ALP? Architecture & Philosophy', slug: 'getting-started/why-alp' },
          ],
        },
        {
          label: 'Guides',
          items: [
            { label: "Designer's Guide", slug: 'guides/designers' },
            { label: "Developer's Guide", slug: 'guides/developers' },
            { label: 'Maintainer & CI/CD Guide', slug: 'guides/maintainers-cicd' },
          ],
        },
        {
          label: 'Reference',
          items: [
            { label: 'Command Reference', slug: 'reference/commands' },
            { label: 'Protocol Specification (.log)', slug: 'reference/specification' },
          ],
        },
      ],
    }),
  ],
});
