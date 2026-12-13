import { ThemeOptions } from "@mui/material";

// Amber on black, old-school radio shack
// Monospace, square corners, wide-tracked buttons

export const AmberTerminalTheme = (): ThemeOptions => ({
    palette: {
        mode: 'dark',
        primary: { main: '#FFB000' },
        secondary: { main: '#ff6a3d' },
        background: { default: '#0a0700', paper: '#14100a' },
        text: { primary: '#ffe8b8', secondary: '#c2a370' },
        alert: {
            main: '#ff7043',
            light: '#ff9a76',
            dark: '#c63f17',
            contrastText: '#2b0d03',
        },
        timeNew: { main: '#6fae3a' },
        timeOld: { main: '#c0392b' },
        timeAging: { main: '#e6a817' },
        timeBrandNew: { main: '#b6f23c' },
        alertBackground: { default: '#14100a', paper: '#312424' },
        newRefRowBg: { main: '#25067180' },
        newRefRowBgHighlight: { main: '#9e42b0' },
        newRefBadge: { main: '#ec7a7a' },
        newBandBadge: { main: '#aacc11' },
    },
    typography: {
        fontFamily: '"JetBrains Mono", "Roboto Mono", "Consolas", "Courier New", monospace',
        fontSize: 13,
        h2: { fontSize: '1.5rem', fontWeight: 700, letterSpacing: '0.04em', textTransform: 'uppercase' },
        button: { textTransform: 'uppercase', fontWeight: 700, letterSpacing: '0.1em' },
    },
    shape: {
        borderRadius: 0,
    },
    components: {
        MuiButton: {
            defaultProps: {
                disableElevation: true,
            },
            styleOverrides: {
                root: {
                    padding: '6px 16px',
                    border: '1px solid currentColor',
                },
                text: {
                    // remove theme's border from text variant buttons
                    border: '0px solid currentColor',
                }
            },
        },
        MuiPaper: {
            styleOverrides: {
                root: { backgroundImage: 'none' },
            },
        },
        MuiCard: {
            styleOverrides: {
                root: ({ theme }) => ({
                    border: `1px solid ${theme.palette.primary.dark}`,
                    boxShadow: 'none',
                }),
            },
        },
    },
});
